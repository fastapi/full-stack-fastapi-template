import os
from dotenv import load_dotenv

import requests

load_dotenv()

def test_created_item_can_be_read(authenticated_user):
    
    run_id, headers = authenticated_user
    base_url = os.environ['BASE_URL']
    
    item_data = {
        "title": f"QA item {run_id}",
        "description": "Created by the API test",
    }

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
