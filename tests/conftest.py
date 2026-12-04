"""
Shared fixtures for the whole test suite.

- Starts the demo app on a free port with its own test database
- Resets the data before every test (tests never depend on each other)
- Opens a fresh browser context per test
- On failure: adds a red "why it failed" banner and saves a screenshot
- Writes reports/report.html and reports/results.csv at the end
"""
import hashlib
import json
import logging
import os
import re
import shutil
import threading
import urllib.request
from pathlib import Path

import pytest
from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from app.app import create_app
from pages import AssetsPage, LoginPage
from reporting import ReportCollector, short_error

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
DATA = Path(__file__).resolve().parent / "data"
USERS = json.loads((DATA / "test_users.json").read_text())

DEFAULT_VIEWPORT = {"width": 1366, "height": 768}


# ------------------------------------------------------------ command line
def pytest_addoption(parser):
    group = parser.getgroup("demo", "Demo / recording options")
    group.addoption("--headed", action="store_true", help="Show the browser window")
    group.addoption("--slowmo", type=int, default=0, help="Delay (ms) between browser actions")
    group.addoption("--report-dir", default=str(REPORTS), help="Directory for this run’s report and evidence")
    group.addoption("--video", action="store_true", help="Record a video of every test")
    group.addoption("--browser-path", default=os.environ.get("CHROME_PATH"),
                    help="Use a specific Chrome/Chromium executable")


def pytest_configure(config):
    expect.set_options(timeout=5_000)
    logging.getLogger("werkzeug").setLevel(logging.WARNING)  # keep test output clean
    config._qa_report_dir = Path(config.getoption("--report-dir")).resolve()
    for sub in ("screenshots", "videos", "traces"):
        (config._qa_report_dir / sub).mkdir(parents=True, exist_ok=True)
    config._qa_report = ReportCollector()


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    outcome = yield
    rep = outcome.get_result()
    setattr(item, "rep_" + rep.when, rep)
    if rep.when == "call" or (rep.when == "setup" and (rep.failed or rep.skipped)):
        item.config._qa_report.add(item, rep)


def pytest_sessionfinish(session, exitstatus):
    report_dir = session.config._qa_report_dir
    report = session.config._qa_report
    if not report.order:
        return
    opts = session.config.option
    report.write_csv(report_dir / "results.csv")
    report.write_html(report_dir / "report.html", {
        "Application:": "IT Asset Inventory (demo)",
        "Browser:": "Chromium" + (" (headed)" if opts.headed else " (headless)"),
        "Default viewport:": f"{DEFAULT_VIEWPORT['width']}x{DEFAULT_VIEWPORT['height']}",
        "Planted bug:": "ON" if os.environ.get("DEMO_BUG") == "1" else "off",
    })


def pytest_terminal_summary(terminalreporter):
    report_dir = terminalreporter.config._qa_report_dir
    if (report_dir / "report.html").exists():
        terminalreporter.write_line(f"\nHTML report: {report_dir / 'report.html'}", bold=True)
        terminalreporter.write_line(f"CSV results: {report_dir / 'results.csv'}")


# ------------------------------------------------------------- app server
@pytest.fixture(scope="session")
def base_url(tmp_path_factory):
    db_path = tmp_path_factory.mktemp("db") / "test_inventory.db"
    app = create_app(db_path=str(db_path), test_mode=True)
    server = make_server("127.0.0.1", 0, app, threaded=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


@pytest.fixture(autouse=True)
def reset_data(base_url):
    """Every test starts with the same 5 seeded assets."""
    req = urllib.request.Request(f"{base_url}/api/test/reset", method="POST")
    urllib.request.urlopen(req).read()


# ------------------------------------------------------------- playwright
@pytest.fixture(scope="session")
def playwright_instance():
    with sync_playwright() as p:
        yield p


@pytest.fixture(scope="session")
def browser(playwright_instance, pytestconfig):
    opts = pytestconfig.option
    launch = {"headless": not opts.headed, "slow_mo": opts.slowmo}
    if opts.browser_path:
        launch["executable_path"] = opts.browser_path
    browser = playwright_instance.chromium.launch(**launch)
    yield browser
    browser.close()


def _safe(name):
    return re.sub(r"[^A-Za-z0-9_.-]+", "_", name)[:120]


@pytest.fixture
def page(browser, base_url, request, pytestconfig):
    marker = request.node.get_closest_marker("viewport")
    viewport = ({"width": marker.args[0], "height": marker.args[1]} if marker else DEFAULT_VIEWPORT)
    report_dir = pytestconfig._qa_report_dir
    ctx_args = {"base_url": base_url, "viewport": viewport}
    if pytestconfig.option.video:
        ctx_args.update(record_video_dir=str(report_dir / "videos" / "_raw"), record_video_size=viewport)
    context = browser.new_context(**ctx_args)
    context.tracing.start(screenshots=True, snapshots=True, sources=True)
    page = context.new_page()
    yield page

    node = request.node
    rep = getattr(node, "rep_call", None)
    collector = pytestconfig._qa_report
    case_id = hashlib.sha256(node.nodeid.encode()).hexdigest()[:10]
    evidence_name = f"{_safe(node.name)}-{case_id}"
    failed = rep is not None and rep.failed
    if failed:
        reason = short_error(rep)
        try:
            page.evaluate("""msg => {
                const d = document.createElement('div');
                d.textContent = 'TEST FAILED: ' + msg;
                Object.assign(d.style, {position: 'fixed', top: '0', left: '0', right: '0',
                  zIndex: 99999, background: '#c0392b', color: '#fff', padding: '12px 16px',
                  font: '600 14px Segoe UI, Arial, sans-serif', whiteSpace: 'pre-wrap',
                  boxShadow: '0 2px 8px rgba(0,0,0,.3)'});
                document.body.appendChild(d);
            }""", f"{node.name} - {reason}")
            shot = report_dir / "screenshots" / f"{evidence_name}.png"
            page.screenshot(path=str(shot), timeout=3_000)
            collector.attach(node.nodeid, "screenshot", f"screenshots/{shot.name}")
        except Exception as error:
            logging.getLogger(__name__).warning("Could not capture screenshot for %s: %s", node.nodeid, error)
    try:
        if failed:
            trace = report_dir / "traces" / f"{evidence_name}.zip"
            context.tracing.stop(path=str(trace))
            collector.attach(node.nodeid, "trace", f"traces/{trace.name}")
        else:
            context.tracing.stop()
    finally:
        context.close()

    video = page.video
    if video is not None:
        target = report_dir / "videos" / f"{evidence_name}.webm"
        shutil.move(video.path(), target)
        collector.attach(node.nodeid, "video", f"videos/{target.name}")


@pytest.fixture
def api(playwright_instance, base_url):
    ctx = playwright_instance.request.new_context(base_url=base_url)
    yield ctx
    ctx.dispose()


# ---------------------------------------------------------- login helpers
@pytest.fixture
def login_as(page):
    def _login(role):
        user = USERS[role]
        LoginPage(page).open().login(user["username"], user["password"])
        expect(page).to_have_url(re.compile(r"/assets$"))
        return AssetsPage(page)
    return _login


@pytest.fixture
def admin(login_as):
    """Signed in as Admin, on the asset list."""
    return login_as("admin")


@pytest.fixture
def store_user(login_as):
    """Signed in as Inventory User, on the asset list."""
    return login_as("inventory_user")
