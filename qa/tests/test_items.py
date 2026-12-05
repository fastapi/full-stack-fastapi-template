import os
from dotenv import load_dotenv
from uuid import uuid4

import requests

load_dotenv()

def test_created_item_can_be_read():
    base_url = "http://localhost:8000/api/v1"
    
    run_id = uuid4().hex[:8]
    email = f"{run_id}-{os.environ['QA_MAIL']}"
    password = os.environ["QA_PASSWORD"]
    
    item_data = {
        "title": f"QA item {run_id}",
        "description": "Created by the API test",
    }

    auth_response = requests.post(
        f"{base_url}/users/signup",
        json={
            "email": str(email),
            "password": str(password),
            "full_name": "QA"
        },
        timeout=5
    )
    assert auth_response.status_code == 200, auth_response.text

    login_response = requests.post(
        f"{base_url}/login/access-token",
        data={
            "username": email,
            "password": password,
        },
        timeout=5,
    )
    assert login_response.status_code == 200, "Login failed"
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    create_response = requests.post(
        f"{base_url}/items/",
        json=item_data,
        headers=headers,
        timeout=5,
    )
    assert create_response.status_code == 200, create_response.text
    item_id = create_response.json()["id"]

    read_response = requests.get(
        f"{base_url}/items/{item_id}",
        headers=headers,
        timeout=5,
    )
    assert read_response.status_code == 200, read_response.text

    item = read_response.json()
    assert item["id"] == item_id
    assert item["title"] == item_data["title"]
    assert item["description"] == item_data["description"]
