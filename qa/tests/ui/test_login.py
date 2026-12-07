import os

from dotenv import load_dotenv
from playwright.sync_api import Page, expect

from qa.pages.login import LoginPage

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
    
    LoginPage(page).login(email, password)
    
    greeting = page.get_by_role("heading", name=f"Hi, {display_name} 👋", exact=True)
    expect(greeting).to_be_visible()


def test_user_can_see_item_created_via_api(authenticated_user, items_client,
                                           page: Page):
    
    run_id, headers, email, password, name = authenticated_user
    
    item_data = {
        "title": f"QA item {run_id}",
        "description": "Created by the API test",
    }

    response = items_client.create_item(item_data)
    assert response.status_code == 200, response.text

    LoginPage(page).open()
    LoginPage(page).login(email, password)
    
    greeting = page.get_by_role("heading", name=f"Hi, {name} 👋", exact=True)
    expect(greeting).to_be_visible()
    
    page.get_by_role("link", name="Items", exact=True).click()
    expect(page.get_by_text(item_data["title"], exact=True)).to_be_visible()
    expect(page.get_by_text(item_data["title"], exact=True)).to_be_visible()
