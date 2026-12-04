from .base_page import BasePage


class LoginPage(BasePage):
    URL = "/login"

    def __init__(self, page):
        super().__init__(page)
        self.username = page.get_by_test_id("username")
        self.password = page.get_by_test_id("password")
        self.submit = page.get_by_test_id("login-button")
        self.error = page.get_by_test_id("login-error")

    def open(self):
        self.page.goto(self.URL)
        return self

    def login(self, username, password):
        self.username.fill(username)
        self.password.fill(password)
        self.submit.click()
