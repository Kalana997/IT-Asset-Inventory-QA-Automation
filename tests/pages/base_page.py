from playwright.sync_api import Page


class BasePage:
    """Shared parts of every page: header, flash messages, sign out."""

    def __init__(self, page: Page):
        self.page = page
        self.flash_success = page.get_by_test_id("flash-success")
        self.flash_error = page.get_by_test_id("flash-error")
        self.current_user = page.get_by_test_id("current-user")
        self.logout_link = page.get_by_test_id("logout")

    def logout(self):
        self.logout_link.click()
