import os

from dotenv import load_dotenv

import requests
import logging

from qa.clients.items import ItemsClient

logger = logging.getLogger(__name__)
load_dotenv()

def test_created_item_can_be_read(authenticated_user):
    
    run_id, headers = authenticated_user
    base_url = os.environ['BASE_URL']
    
    item_data = {
        "title": f"QA item {run_id}",
        "description": "Created by the API test",
    }
    
    client = ItemsClient(base_url, headers)
    response = client.create_item(item_data)
    assert response.status_code == 200, response.text
    
    item_id = response.json()["id"]
    logger.info(f"Get item: {item_id}")
    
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


def test_create_item_requires_title(authenticated_user):
    _, headers = authenticated_user
    base_url = os.environ['BASE_URL']
    
    item_data = {
        "description": "Item without a title",
    }

    client = ItemsClient(base_url, headers)
    response = client.create_item(item_data)

    assert response.status_code == 422, (
        f"Expected 422, got {response.status_code}"
    )
    
    errors = response.json()["detail"]
    locations = [error["loc"] for error in errors]
    assert ["body", "title"] in locations, f"Unexpected error fields: {locations}"
