from .base_page import BasePage


class AssetFormPage(BasePage):
    URL = "/assets/new"

    def __init__(self, page):
        super().__init__(page)
        self.title = page.get_by_test_id("form-title")
        self.serial = page.get_by_test_id("serial")
        self.asset_type = page.get_by_test_id("asset-type")
        self.brand = page.get_by_test_id("brand")
        self.model = page.get_by_test_id("model")
        self.location = page.get_by_test_id("location")
        self.status = page.get_by_test_id("status")
        self.save_button = page.get_by_test_id("save-button")
        self.cancel_button = page.get_by_test_id("cancel-button")

    def open(self):
        self.page.goto(self.URL)
        return self

    def error(self, field):
        return self.page.get_by_test_id(f"error-{field}")

    def scan_barcode(self, code):
        """Behave like a USB barcode scanner: type fast, then press Enter."""
        self.serial.click()
        self.serial.press_sequentially(code, delay=15)
        self.serial.press("Enter")

    def fill(self, serial="", asset_type="", brand="", model="", location="", status=""):
        self.serial.fill(serial)
        self.asset_type.select_option(asset_type)
        self.brand.fill(brand)
        self.model.fill(model)
        self.location.select_option(location)
        self.status.select_option(status)

    def save(self):
        self.save_button.click()

    def add(self, **asset):
        self.fill(**asset)
        self.save()
