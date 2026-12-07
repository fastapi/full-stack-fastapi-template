import os
from uuid import uuid4

import pytest
import requests
import logging

from dotenv import load_dotenv

from qa.clients.items import ItemsClient

logger = logging.getLogger(__name__)
load_dotenv()

@pytest.fixture
def authenticated_user():
    
    run_id = uuid4().hex[:8]
    email = f"{run_id}-{os.environ['QA_MAIL']}"
    password = os.environ["QA_PASSWORD"]
    name = uuid4().hex[:8]
    
    logger.info(f"Registered user: {email}")
    auth_response = requests.post(
        f"{os.environ['BASE_URL']}/users/signup",
        json={
            "email": str(email),
            "password": str(password),
            "full_name": str(name),
        },
        timeout=5
    )
    assert auth_response.status_code == 200, auth_response.text
    
    logger.info(f"Login user: {email}")
    login_response = requests.post(
        f"{os.environ['BASE_URL']}/login/access-token",
        data={
            "username": email,
            "password": password,
        },
        timeout=5,
    )
    assert login_response.status_code == 200, "Login failed"
    
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        yield run_id, headers, email, password, name
    finally:
        logger.info(f"Delete user: {email}")
        response = requests.delete(
            f"{os.environ['BASE_URL']}/users/me",
            headers=headers,
            timeout=5,
        )
        assert response.status_code == 200, (
            f"User cleanup failed: HTTP {response.status_code}"
        )

@pytest.fixture
def items_client(authenticated_user):
    run_id, headers, _, _, _ = authenticated_user
    client = ItemsClient(os.environ['BASE_URL'], headers)
    return client
    