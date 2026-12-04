import json
import re
from pathlib import Path

import pytest
from playwright.sync_api import expect

from pages import AssetFormPage, AssetsPage

SERIAL_CASES = json.loads((Path(__file__).parent / "data" / "serial_validation.json").read_text())

NEW_CPU = dict(serial="CPU-100500", asset_type="CPU", brand="HP", model="EliteDesk 800 G6",
               location="IT Division", status="In Store")


@pytest.mark.smoke
def test_add_cpu_successfully(admin, page):
    """TC-ADD-01: Admin adds a new CPU and it appears in the asset list"""
    admin.add_button.click()
    form = AssetFormPage(page)
    expect(form.title).to_have_text("Add Asset")
    form.add(**NEW_CPU)

    assets = AssetsPage(page)
    expect(assets.flash_success).to_have_text("Asset CPU-100500 added successfully.")
    row = assets.row("CPU-100500")
    expect(row).to_be_visible()
    expect(row.get_by_test_id("cell-brand")).to_have_text("HP")
    expect(row.get_by_test_id("cell-status")).to_have_text("In Store")
    expect(assets.rows).to_have_count(6)


def test_add_monitor_by_barcode_scan(store_user, page):
    """TC-ADD-02: Scanning a barcode fills the serial and moves to the next field without submitting"""
    form = AssetFormPage(page).open()
    form.scan_barcode("mon-777001")

    expect(page).to_have_url(re.compile(r"/assets/new$"))  # Enter did not submit
    expect(form.serial).to_have_value("MON-777001")   # trimmed + upper-cased
    expect(form.asset_type).to_be_focused()            # cursor moved to Type

    form.asset_type.select_option("Monitor")
    form.brand.fill("LG")
    form.location.select_option("Stores")
    form.status.select_option("In Store")
    form.save()

    expect(AssetsPage(page).row("MON-777001")).to_be_visible()


@pytest.mark.parametrize("case", SERIAL_CASES, ids=[c["case"] for c in SERIAL_CASES])
def test_serial_validation(admin, page, case):
    """TC-ADD-03: Invalid or duplicate serial numbers are rejected (data-driven)"""
    form = AssetFormPage(page).open()
    form.add(**{**NEW_CPU, "serial": case["serial"]})

    expect(form.error("serial")).to_contain_text(case["error"])
    expect(form.title).to_have_text("Add Asset")  # not saved, still on the form


def test_lowercase_serial_saved_in_uppercase(admin, page):
    """TC-ADD-04: A serial typed in lowercase is saved in uppercase"""
    AssetFormPage(page).open().add(**{**NEW_CPU, "serial": "cpu-100600"})
    expect(AssetsPage(page).row("CPU-100600")).to_be_visible()


def test_required_fields(admin, page):
    """TC-ADD-05: Submitting an empty form shows an error under every required field"""
    form = AssetFormPage(page).open()
    form.save()
    expect(form.error("serial")).to_have_text("Barcode / serial number is required.")
    expect(form.error("asset_type")).to_have_text("Select an asset type.")
    expect(form.error("brand")).to_have_text("Brand is required.")
    expect(form.error("location")).to_have_text("Select a location.")
    expect(form.error("status")).to_have_text("Select a status.")


def test_brand_cannot_be_only_spaces(admin, page):
    """TC-ADD-06: A brand made of spaces only is treated as empty"""
    form = AssetFormPage(page).open()
    form.add(**{**NEW_CPU, "brand": "    "})
    expect(form.error("brand")).to_have_text("Brand is required.")


def test_form_keeps_values_after_error(admin, page):
    """TC-ADD-07: After a validation error, the values the user entered are kept"""
    form = AssetFormPage(page).open()
    form.add(**{**NEW_CPU, "serial": "BAD"})
    expect(form.brand).to_have_value("HP")
    expect(form.model).to_have_value("EliteDesk 800 G6")
    expect(form.location).to_have_value("IT Division")


def test_cancel_does_not_save(admin, page):
    """TC-ADD-08: Cancel returns to the list without saving anything"""
    form = AssetFormPage(page).open()
    form.fill(**NEW_CPU)
    form.cancel_button.click()
    assets = AssetsPage(page)
    expect(assets.rows).to_have_count(5)
    expect(assets.row("CPU-100500")).to_have_count(0)
