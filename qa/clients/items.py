import logging

import requests

logger = logging.getLogger(__name__)

class ItemsClient:
    
    def __init__(self, base_url, headers):
        self.base_url = base_url
        self.headers = headers
    
    def create_item(self, payload):
    
        response = requests.post(
            f"{self.base_url}/items/",
            json=payload,
            headers=self.headers,
            timeout=5,
        )
        logger.info(
            "POST /items/ -> %s (%.0f ms)",
            response.status_code,
            response.elapsed.total_seconds() * 1000,
        )
        return response