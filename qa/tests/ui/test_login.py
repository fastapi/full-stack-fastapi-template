import os
from uuid import uuid4

from dotenv import load_dotenv
from playwright.sync_api import Page, expect

load_dotenv()

def test_new_user_can_register_and_log_in(page: Page, new_ui_user):
    
    user = new_ui_user
    email = user["email"]
    password = user["password"]
    display_name = os.environ["QA_UI_NAME"]
    
    page.goto("http://localhost:8000/signup")
    page.get_by_label("Full Name", exact=True).fill(display_name)
    page.get_by_label("Email", exact=True).fill(email)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_label("Confirm Password", exact=True).fill(password)
    
    with page.expect_response(
            lambda r: r.request.method == "POST" and r.url.endswith("/users/signup")
    ) as signup:
        page.get_by_role("button", name="Sign Up", exact=True).click()
    
    new_ui_user["registered"] = signup.value.ok
    
    expect(page).to_have_url("http://localhost:8000/login")
    expect(page.get_by_role("heading", name="Login to your account", exact=True)).to_be_visible()
    
    page.get_by_label("Email", exact=True).fill(email)
    page.get_by_label("Password", exact=True).fill(password)
    page.get_by_role("button", name="Log In", exact=True).click()
    
    greeting = page.get_by_role("heading", name=f"Hi, {display_name} 👋", exact=True)
    expect(greeting).to_be_visible()
    