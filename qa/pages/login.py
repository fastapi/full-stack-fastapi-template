from playwright.sync_api import Page, expect


class LoginPage:
    
    def __init__(self, page: Page):
        self.page = page
    
    def open(self) -> None:
        self.page.goto("http://localhost:8000/login")
    
    def login(self, email: str, password: str) -> None:
        self.page.get_by_label("Email", exact=True).fill(email)
        self.page.get_by_label("Password", exact=True).fill(password)
        self.page.get_by_role("button", name="Log In", exact=True).click()
        