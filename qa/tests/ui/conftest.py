import os
from uuid import uuid4

import pytest
import requests
from dotenv import load_dotenv

load_dotenv()

@pytest.fixture
def new_ui_user():
    user = {
        "email": f"qa-{uuid4().hex[:8]}@example.com",
        "password": os.environ["QA_UI_PASSWORD"],
        "registered": False,
    }
    yield user

    if not user["registered"]:
        return

    base_url = os.environ["BASE_URL"].rstrip("/")
    login = requests.post(
        f"{base_url}/login/access-token",
        data={"username": user["email"], "password": user["password"]},
        timeout=5,
    )
    assert login.status_code == 200, f"Cleanup login failed: {login.status_code}"

    token = login.json()["access_token"]
    response = requests.delete(
        f"{base_url}/users/me",
        headers={"Authorization": f"Bearer {token}"},
        timeout=5,
    )
    assert response.status_code == 200, f"Cleanup failed: {response.status_code}"