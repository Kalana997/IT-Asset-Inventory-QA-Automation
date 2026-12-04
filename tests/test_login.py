import re

import pytest
from playwright.sync_api import expect

from conftest import USERS
from pages import AssetsPage, LoginPage


@pytest.mark.smoke
def test_admin_can_sign_in(page):
    """TC-LOG-01: Admin signs in with valid credentials and lands on the asset list"""
    login = LoginPage(page).open()
    login.login(USERS["admin"]["username"], USERS["admin"]["password"])

    assets = AssetsPage(page)
    expect(page).to_have_url(re.compile(r"/assets$"))
    expect(assets.current_user).to_have_text(USERS["admin"]["label"])
    expect(assets.rows).to_have_count(5)


@pytest.mark.smoke
def test_inventory_user_can_sign_in(page):
    """TC-LOG-02: Inventory User signs in with valid credentials"""
    LoginPage(page).open().login(USERS["inventory_user"]["username"],
                                 USERS["inventory_user"]["password"])
    expect(AssetsPage(page).current_user).to_have_text(USERS["inventory_user"]["label"])


@pytest.mark.parametrize("username, password, message", [
    pytest.param("admin", "wrong-pass", "Invalid username or password.", id="wrong_password"),
    pytest.param("nobody", "Admin@123", "Invalid username or password.", id="unknown_user"),
    pytest.param("", "", "Username and password are required.", id="empty_fields"),
    pytest.param("admin", "", "Username and password are required.", id="empty_password"),
    pytest.param("admin", "admin@123", "Invalid username or password.", id="password_case"),
])
def test_invalid_sign_in_is_rejected(page, username, password, message):
    """TC-LOG-03: Invalid sign-in attempts show an error and stay on the login page"""
    login = LoginPage(page).open()
    login.login(username, password)
    expect(login.error).to_have_text(message)
    expect(page).to_have_url(re.compile(r"/login"))


def test_password_is_masked(page):
    """TC-LOG-04: Password field hides what the user types"""
    login = LoginPage(page).open()
    expect(login.password).to_have_attribute("type", "password")


def test_username_is_not_case_sensitive(page):
    """TC-LOG-05: Username works in capital letters (ADMIN)"""
    LoginPage(page).open().login("ADMIN", USERS["admin"]["password"])
    expect(page).to_have_url(re.compile(r"/assets$"))


def test_sign_out_ends_session(admin, page):
    """TC-LOG-06: Signing out returns to login and the asset list is no longer reachable"""
    admin.logout()
    expect(page).to_have_url(re.compile(r"/login"))
    expect(admin.flash_success).to_have_text("You have been signed out.")

    page.goto("/assets")
    expect(page).to_have_url(re.compile(r"/login\?next=/assets"))


def test_protected_page_needs_login(page):
    """TC-LOG-07: Opening the asset list without signing in redirects to login with a message"""
    page.goto("/assets/new")
    login = LoginPage(page)
    expect(page).to_have_url(re.compile(r"/login\?next=/assets/new"))
    expect(login.flash_error).to_have_text("Please sign in to continue.")

    # After signing in, the user is sent back to the page they wanted.
    login.login(USERS["admin"]["username"], USERS["admin"]["password"])
    expect(page).to_have_url(re.compile(r"/assets/new$"))
