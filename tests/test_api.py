"""API tests: same rules as the UI, checked directly over HTTP."""
import pytest
from playwright.sync_api import expect

from conftest import USERS

NEW_MONITOR = {"serial": "MON-400200", "asset_type": "Monitor", "brand": "Dell",
               "model": "E2222H", "location": "Stores", "status": "In Store"}


def token_for(api, role):
    user = USERS[role]
    res = api.post("/api/login", data={"username": user["username"], "password": user["password"]})
    assert res.status == 200
    return res.json()["token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.smoke
def test_api_login_returns_token(api):
    """TC-API-01: POST /api/login with valid credentials returns a token and role"""
    res = api.post("/api/login", data={"username": "admin", "password": "Admin@123"})
    assert res.status == 200
    body = res.json()
    assert len(body["token"]) == 32
    assert body["role"] == "admin"


def test_api_login_wrong_password(api):
    """TC-API-02: POST /api/login with a wrong password returns 401"""
    res = api.post("/api/login", data={"username": "admin", "password": "nope"})
    assert res.status == 401
    assert res.json()["error"] == "Invalid username or password."


def test_api_requires_token(api):
    """TC-API-03: GET /api/assets without a token returns 401"""
    assert api.get("/api/assets").status == 401


def test_api_list_assets(api):
    """TC-API-04: GET /api/assets returns the 5 seeded assets with all fields"""
    res = api.get("/api/assets", headers=auth(token_for(api, "inventory_user")))
    assert res.status == 200
    assets = res.json()
    assert len(assets) == 5
    assert set(assets[0]) >= {"id", "serial", "asset_type", "brand", "location", "status"}


def test_api_create_asset_then_visible_in_ui(api, admin):
    """TC-API-05: An asset created through the API shows up in the web UI (API + UI check)"""
    res = api.post("/api/assets", data=NEW_MONITOR, headers=auth(token_for(api, "inventory_user")))
    assert res.status == 201
    assert res.json()["added_by"] == "store"

    admin.open()
    expect(admin.row("MON-400200")).to_be_visible()


def test_api_create_invalid_asset(api):
    """TC-API-06: POST /api/assets with bad data returns 400 and field errors"""
    bad = {**NEW_MONITOR, "serial": "x", "brand": ""}
    res = api.post("/api/assets", data=bad, headers=auth(token_for(api, "admin")))
    assert res.status == 400
    errors = res.json()["errors"]
    assert "serial" in errors and "brand" in errors


def test_api_delete_forbidden_for_inventory_user(api):
    """TC-API-07: DELETE /api/assets/{id} as Inventory User returns 403"""
    res = api.delete("/api/assets/1", headers=auth(token_for(api, "inventory_user")))
    assert res.status == 403


def test_api_admin_delete(api):
    """TC-API-08: DELETE /api/assets/{id} as Admin returns 204, then 404 on repeat"""
    token = token_for(api, "admin")
    assert api.delete("/api/assets/1", headers=auth(token)).status == 204
    assert api.delete("/api/assets/1", headers=auth(token)).status == 404
