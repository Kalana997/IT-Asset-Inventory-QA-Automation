import pytest
from playwright.sync_api import expect

from pages import AssetFormPage, AssetsPage


def test_edit_status_to_under_repair(store_user, page):
    """TC-EDT-01: Changing a CPU's status to 'Under Repair' is saved and shown in the list"""
    store_user.edit("CPU-100231")
    form = AssetFormPage(page)
    expect(form.title).to_have_text("Edit Asset")
    expect(form.serial).to_have_value("CPU-100231")
    form.status.select_option("Under Repair")
    form.location.select_option("Workshop")
    form.save()

    assets = AssetsPage(page)
    expect(assets.flash_success).to_have_text("Asset CPU-100231 updated.")
    row = assets.row("CPU-100231")
    expect(row.get_by_test_id("cell-status")).to_have_text("Under Repair")
    expect(row.get_by_test_id("cell-location")).to_have_text("Workshop")


def test_edit_to_duplicate_serial_is_rejected(admin, page):
    """TC-EDT-02: An asset cannot be renamed to a serial that already exists"""
    admin.edit("CPU-100232")
    form = AssetFormPage(page)
    form.serial.fill("CPU-100231")
    form.save()
    expect(form.error("serial")).to_have_text("An asset with serial CPU-100231 already exists.")


@pytest.mark.smoke
def test_admin_can_delete_asset(admin):
    """TC-DEL-01: Admin deletes an asset and it disappears from the list"""
    admin.delete("MON-200452")
    expect(admin.flash_success).to_have_text("Asset MON-200452 deleted.")
    expect(admin.row("MON-200452")).to_have_count(0)
    expect(admin.rows).to_have_count(4)


def test_inventory_user_has_no_delete_button(store_user):
    """TC-ROL-01: Inventory User does not see any Delete buttons"""
    expect(store_user.rows).to_have_count(5)
    expect(store_user.delete_buttons).to_have_count(0)


def test_inventory_user_cannot_delete_by_url(store_user, page):
    """TC-ROL-02: Inventory User is blocked (403) even when sending the delete request directly"""
    response = page.request.post("/assets/1/delete")
    assert response.status == 403
    store_user.open()
    expect(store_user.rows).to_have_count(5)  # nothing was deleted


def test_unknown_asset_shows_404(admin, page):
    """TC-EDT-03: Opening an asset that does not exist shows a 404 page"""
    page.goto("/assets/9999/edit")
    expect(page.get_by_test_id("error-code")).to_have_text("Error 404")
