import os

import pytest
from dotenv import load_dotenv

import requests
import logging

logger = logging.getLogger(__name__)
load_dotenv()


def test_created_item_can_be_read(authenticated_user, items_client):
    
    run_id, headers, _, _, _ = authenticated_user
    base_url = os.environ['BASE_URL']
    
    item_data = {
        "title": f"QA item {run_id}",
        "description": "Created by the API test",
    }

    response = items_client.create_item(item_data)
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


@pytest.mark.parametrize(
    "title_fields",
    [
        pytest.param({}, id="missing"),
        pytest.param({"title": None}, id="null"),
        pytest.param({"title": ""}, id="empty"),
        pytest.param({"title": "a" * 256}, id="too-long"),
    ],
)
def test_create_item_rejects_invalid_title(title_fields, items_client):
    
    item_data = {"description": "Validation test", **title_fields}

    response = items_client.create_item(item_data)
    assert response.status_code == 422, (
        f"Expected 422, got {response.status_code}"
    )
    
    errors = response.json()["detail"]
    locations = [error["loc"] for error in errors]
    assert ["body", "title"] in locations, f"Unexpected error fields: {locations}"


@pytest.mark.parametrize(
    "title_fields",
    [
        pytest.param({"title": "a"}, id="length 1"),
        pytest.param({"title": "a"*255}, id="length 255"),
    ],
)
def test_create_item_accepts_title_at_length_limits(title_fields, items_client):

    item_data = {"description": "Validation test", **title_fields}

    response = items_client.create_item(item_data)
    assert response.status_code == 200, (
        f"Expected 200, got {response.status_code}"
    )
    
    assert response.json()["title"] == item_data["title"]
