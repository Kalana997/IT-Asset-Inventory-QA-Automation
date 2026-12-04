"""
IT Asset Inventory - demo web app (the "system under test").

A small, self-contained copy of a CPU / monitor inventory system:
- Login with two roles: Admin and Inventory User
- Add an asset by scanning (or typing) its barcode / serial number
- Search and filter the asset list
- Edit an asset's status and location
- Delete an asset (Admin only)
- A small JSON API used by the API tests

It holds NO real company data. Everything lives in a local SQLite file.

Run it on its own:   python app/app.py      -> http://127.0.0.1:5000
"""
import os
import re
import secrets
import sqlite3
from functools import wraps

from flask import (Flask, abort, flash, g, jsonify, redirect, render_template,
                   request, session, url_for)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

USERS = {
    "admin": {"password": "Admin@123", "role": "admin", "name": "System Admin"},
    "store": {"password": "Store@123", "role": "inventory_user", "name": "Inventory User"},
}

ASSET_TYPES = ["CPU", "Monitor"]
LOCATIONS = ["Head Office", "IT Division", "Workshop", "Stores", "Finance Division"]
STATUSES = ["In Store", "In Use", "Under Repair", "Disposed"]
SERIAL_PATTERN = re.compile(r"^[A-Z0-9-]{6,20}$")

API_TOKENS = {}  # token -> username


def create_app(db_path=None, test_mode=False):
    app = Flask(__name__, template_folder=os.path.join(BASE_DIR, "templates"),
                static_folder=os.path.join(BASE_DIR, "static"))
    app.config["SECRET_KEY"] = os.environ.get("APP_SECRET", secrets.token_hex(16))
    app.config["DB_PATH"] = db_path or os.path.join(BASE_DIR, "inventory.db")
    app.config["TEST_MODE"] = test_mode or os.environ.get("APP_TEST_MODE") == "1"
    # Optional planted bug so the demo can show a failing test + screenshot.
    app.config["DEMO_BUG"] = os.environ.get("DEMO_BUG") == "1"

    # ------------------------------------------------------------------ db
    def get_db():
        if "db" not in g:
            g.db = sqlite3.connect(app.config["DB_PATH"])
            g.db.row_factory = sqlite3.Row
        return g.db

    @app.teardown_appcontext
    def close_db(_exc):
        db = g.pop("db", None)
        if db is not None:
            db.close()

    def init_db(seed=True):
        con = sqlite3.connect(app.config["DB_PATH"])
        con.executescript("""
            DROP TABLE IF EXISTS assets;
            CREATE TABLE assets (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                serial TEXT UNIQUE NOT NULL,
                asset_type TEXT NOT NULL,
                brand TEXT NOT NULL,
                model TEXT,
                location TEXT NOT NULL,
                status TEXT NOT NULL,
                added_by TEXT NOT NULL
            );
        """)
        if seed:
            con.executemany(
                "INSERT INTO assets (serial, asset_type, brand, model, location, status, added_by)"
                " VALUES (?,?,?,?,?,?,?)",
                [
                    ("CPU-100231", "CPU", "Dell", "OptiPlex 7090", "IT Division", "In Use", "admin"),
                    ("CPU-100232", "CPU", "HP", "ProDesk 400 G7", "Workshop", "Under Repair", "admin"),
                    ("MON-200451", "Monitor", "Dell", "P2422H", "Head Office", "In Use", "store"),
                    ("MON-200452", "Monitor", "Samsung", "S24R350", "Stores", "In Store", "store"),
                    ("CPU-100233", "CPU", "Lenovo", "ThinkCentre M70s", "Finance Division", "In Use", "admin"),
                ],
            )
        con.commit()
        con.close()

    app.init_db = init_db
    if not os.path.exists(app.config["DB_PATH"]):
        init_db()

    # ------------------------------------------------------------- helpers
    def login_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if "user" not in session:
                flash("Please sign in to continue.", "error")
                return redirect(url_for("login", next=request.path))
            return view(*args, **kwargs)
        return wrapped

    def admin_required(view):
        @wraps(view)
        def wrapped(*args, **kwargs):
            if session.get("role") != "admin":
                abort(403)
            return view(*args, **kwargs)
        return wrapped

    def validate_asset(form, current_id=None):
        errors = {}
        serial = (form.get("serial") or "").strip().upper()
        if not serial:
            errors["serial"] = "Barcode / serial number is required."
        elif not SERIAL_PATTERN.match(serial):
            errors["serial"] = "Serial must be 6-20 characters: letters, numbers or '-'."
        else:
            row = get_db().execute("SELECT id FROM assets WHERE serial = ?", (serial,)).fetchone()
            if row and row["id"] != current_id:
                errors["serial"] = f"An asset with serial {serial} already exists."
        if form.get("asset_type") not in ASSET_TYPES:
            errors["asset_type"] = "Select an asset type."
        if not (form.get("brand") or "").strip():
            errors["brand"] = "Brand is required."
        if form.get("location") not in LOCATIONS:
            errors["location"] = "Select a location."
        if form.get("status") not in STATUSES:
            errors["status"] = "Select a status."
        return serial, errors

    @app.context_processor
    def inject_globals():
        return {"current_user": session.get("user"), "current_role": session.get("role"),
                "current_name": session.get("name")}

    # ---------------------------------------------------------------- auth
    @app.route("/")
    def index():
        return redirect(url_for("assets") if "user" in session else url_for("login"))

    @app.route("/login", methods=["GET", "POST"])
    def login():
        error = None
        if request.method == "POST":
            username = (request.form.get("username") or "").strip().lower()
            password = request.form.get("password") or ""
            user = USERS.get(username)
            if not username or not password:
                error = "Username and password are required."
            elif not user or user["password"] != password:
                error = "Invalid username or password."
            else:
                session.clear()
                session.update(user=username, role=user["role"], name=user["name"])
                nxt = request.args.get("next")
                if nxt and nxt.startswith("/") and not nxt.startswith("//"):
                    return redirect(nxt)
                return redirect(url_for("assets"))
        return render_template("login.html", error=error)

    @app.route("/logout")
    def logout():
        session.clear()
        flash("You have been signed out.", "success")
        return redirect(url_for("login"))

    # -------------------------------------------------------------- assets
    @app.route("/assets")
    @login_required
    def assets():
        q = (request.args.get("q") or "").strip()
        asset_type = request.args.get("type") or ""
        sql, params = "SELECT * FROM assets WHERE 1=1", []
        if q:
            if app.config["DEMO_BUG"]:
                # Planted bug: search becomes case-sensitive.
                sql += " AND (serial GLOB ? OR brand GLOB ? OR model GLOB ?)"
                params += [f"*{q}*"] * 3
            else:
                sql += " AND (serial LIKE ? OR brand LIKE ? OR model LIKE ?)"
                params += [f"%{q}%"] * 3
        if asset_type in ASSET_TYPES:
            sql += " AND asset_type = ?"
            params.append(asset_type)
        rows = get_db().execute(sql + " ORDER BY id DESC", params).fetchall()
        return render_template("assets.html", assets=rows, q=q, asset_type=asset_type,
                               types=ASSET_TYPES)

    @app.route("/assets/new", methods=["GET", "POST"])
    @login_required
    def add_asset():
        form, errors = {}, {}
        if request.method == "POST":
            form = request.form
            serial, errors = validate_asset(form)
            if not errors:
                db = get_db()
                db.execute(
                    "INSERT INTO assets (serial, asset_type, brand, model, location, status, added_by)"
                    " VALUES (?,?,?,?,?,?,?)",
                    (serial, form["asset_type"], form["brand"].strip(), form.get("model", "").strip(),
                     form["location"], form["status"], session["user"]))
                db.commit()
                flash(f"Asset {serial} added successfully.", "success")
                return redirect(url_for("assets"))
        return render_template("asset_form.html", form=form, errors=errors, mode="add",
                               types=ASSET_TYPES, locations=LOCATIONS, statuses=STATUSES)

    @app.route("/assets/<int:asset_id>/edit", methods=["GET", "POST"])
    @login_required
    def edit_asset(asset_id):
        db = get_db()
        asset = db.execute("SELECT * FROM assets WHERE id = ?", (asset_id,)).fetchone()
        if asset is None:
            abort(404)
        errors = {}
        form = dict(asset)
        if request.method == "POST":
            form = request.form
            serial, errors = validate_asset(form, current_id=asset_id)
            if not errors:
                db.execute(
                    "UPDATE assets SET serial=?, asset_type=?, brand=?, model=?, location=?, status=?"
                    " WHERE id=?",
                    (serial, form["asset_type"], form["brand"].strip(), form.get("model", "").strip(),
                     form["location"], form["status"], asset_id))
                db.commit()
                flash(f"Asset {serial} updated.", "success")
                return redirect(url_for("assets"))
        return render_template("asset_form.html", form=form, errors=errors, mode="edit",
                               asset_id=asset_id, types=ASSET_TYPES, locations=LOCATIONS,
                               statuses=STATUSES)

    @app.route("/assets/<int:asset_id>/delete", methods=["POST"])
    @login_required
    @admin_required
    def delete_asset(asset_id):
        db = get_db()
        asset = db.execute("SELECT serial FROM assets WHERE id = ?", (asset_id,)).fetchone()
        if asset is None:
            abort(404)
        db.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
        db.commit()
        flash(f"Asset {asset['serial']} deleted.", "success")
        return redirect(url_for("assets"))

    @app.errorhandler(403)
    def forbidden(_e):
        return render_template("error.html", code=403,
                               message="You do not have permission to do that."), 403

    @app.errorhandler(404)
    def not_found(_e):
        return render_template("error.html", code=404, message="Page not found."), 404

    # ----------------------------------------------------------------- API
    def api_user():
        auth = request.headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            return API_TOKENS.get(auth[7:])
        return None

    @app.route("/api/login", methods=["POST"])
    def api_login():
        data = request.get_json(silent=True) or {}
        user = USERS.get((data.get("username") or "").lower())
        if not user or user["password"] != data.get("password"):
            return jsonify(error="Invalid username or password."), 401
        token = secrets.token_hex(16)
        API_TOKENS[token] = data["username"].lower()
        return jsonify(token=token, role=user["role"])

    @app.route("/api/assets", methods=["GET", "POST"])
    def api_assets():
        username = api_user()
        if not username:
            return jsonify(error="Unauthorized"), 401
        db = get_db()
        if request.method == "GET":
            rows = db.execute("SELECT * FROM assets ORDER BY id").fetchall()
            return jsonify([dict(r) for r in rows])
        data = request.get_json(silent=True) or {}
        serial, errors = validate_asset(data)
        if errors:
            return jsonify(errors=errors), 400
        cur = db.execute(
            "INSERT INTO assets (serial, asset_type, brand, model, location, status, added_by)"
            " VALUES (?,?,?,?,?,?,?)",
            (serial, data["asset_type"], data["brand"].strip(), (data.get("model") or "").strip(),
             data["location"], data["status"], username))
        db.commit()
        row = db.execute("SELECT * FROM assets WHERE id = ?", (cur.lastrowid,)).fetchone()
        return jsonify(dict(row)), 201

    @app.route("/api/assets/<int:asset_id>", methods=["DELETE"])
    def api_delete(asset_id):
        username = api_user()
        if not username:
            return jsonify(error="Unauthorized"), 401
        if USERS[username]["role"] != "admin":
            return jsonify(error="Forbidden"), 403
        db = get_db()
        if db.execute("SELECT 1 FROM assets WHERE id = ?", (asset_id,)).fetchone() is None:
            return jsonify(error="Not found"), 404
        db.execute("DELETE FROM assets WHERE id = ?", (asset_id,))
        db.commit()
        return "", 204

    # Only available when the app runs for the test suite.
    @app.route("/api/test/reset", methods=["POST"])
    def api_reset():
        if not app.config["TEST_MODE"]:
            abort(404)
        init_db(seed=True)
        API_TOKENS.clear()
        return jsonify(status="reset")

    return app


if __name__ == "__main__":
    create_app().run(debug=False, port=int(os.environ.get("PORT", 5000)))
