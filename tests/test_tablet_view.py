"""Inventory users work on tablets, so key screens are checked at tablet sizes."""
import pytest
from playwright.sync_api import expect

from pages import AssetFormPage, LoginPage

TABLET_PORTRAIT = (768, 1024)
TABLET_LANDSCAPE = (1024, 768)


def page_fits_screen(page):
    """True when the page has no sideways scrolling."""
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")


@pytest.mark.viewport(*TABLET_PORTRAIT)
def test_login_fits_tablet(page):
    """TC-TAB-01: Login page fits a 768px tablet screen with no sideways scrolling"""
    login = LoginPage(page).open()
    expect(login.submit).to_be_visible()
    assert page_fits_screen(page)


@pytest.mark.viewport(*TABLET_PORTRAIT)
def test_asset_list_fits_tablet_portrait(store_user, page):
    """TC-TAB-02: Asset list fits a 768px tablet (portrait); Add button and search are visible"""
    expect(store_user.add_button).to_be_in_viewport()
    expect(store_user.search_input).to_be_visible()
    assert page_fits_screen(page)


@pytest.mark.viewport(*TABLET_LANDSCAPE)
def test_asset_list_fits_tablet_landscape(store_user, page):
    """TC-TAB-03: Asset list fits a 1024px tablet (landscape)"""
    expect(store_user.rows).to_have_count(5)
    assert page_fits_screen(page)


@pytest.mark.viewport(*TABLET_PORTRAIT)
def test_add_asset_on_tablet(store_user, page):
    """TC-TAB-04: A full add-asset flow works on a 768px tablet"""
    form = AssetFormPage(page).open()
    assert page_fits_screen(page)
    form.add(serial="MON-300100", asset_type="Monitor", brand="AOC", model="24B2XH",
             location="Head Office", status="In Use")
    expect(store_user.row("MON-300100")).to_be_visible()
