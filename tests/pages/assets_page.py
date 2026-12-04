from .base_page import BasePage


class AssetsPage(BasePage):
    URL = "/assets"

    def __init__(self, page):
        super().__init__(page)
        self.add_button = page.get_by_test_id("add-asset-button")
        self.search_input = page.get_by_test_id("search-input")
        self.type_filter = page.get_by_test_id("type-filter")
        self.search_button = page.get_by_test_id("search-button")
        self.result_count = page.get_by_test_id("result-count")
        self.rows = page.get_by_test_id("asset-row")
        self.empty_state = page.get_by_test_id("empty-state")
        self.delete_buttons = page.get_by_test_id("delete-button")

    def open(self):
        self.page.goto(self.URL)
        return self

    def search(self, text, asset_type=""):
        self.search_input.fill(text)
        self.type_filter.select_option(asset_type)
        self.search_button.click()

    def row(self, serial):
        return self.page.locator(f'[data-testid="asset-row"][data-serial="{serial}"]')

    def serials(self):
        return self.page.get_by_test_id("cell-serial").all_inner_texts()

    def column(self, testid):
        return self.page.get_by_test_id(testid).all_inner_texts()

    def edit(self, serial):
        self.row(serial).get_by_test_id("edit-button").click()

    def delete(self, serial):
        self.row(serial).get_by_test_id("delete-button").click()
