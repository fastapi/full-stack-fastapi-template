import logging
import os

import pytest
import requests
from dotenv import load_dotenv

load_dotenv()
logger = logging.getLogger(__name__)

@pytest.mark.skip
def test_delete_all_users():

    login_response = requests.post(
        f"{os.environ['BASE_URL']}/login/access-token",
        data={
            "username": os.environ['FIRST_SUPERUSER'],
            "password": os.environ['FIRST_SUPERUSER_PASSWORD'],
        },
        timeout=5,
    )
    token = login_response.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    all_users_response = requests.get(f"{os.environ['BASE_URL']}/users",
                                      headers=headers,
                                      timeout=5)

    data = all_users_response.json()["data"]
    for i in range(len(data)):
        if not data[i]['is_superuser']:
            logger.info(f"Delete user {data[i]['id']}")
            requests.delete(f"{os.environ['BASE_URL']}/users/{data[i]['id']}",
                            headers=headers,
                            timeout=5)
        
    
    
    