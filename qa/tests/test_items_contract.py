import json
from pathlib import Path

from jsonschema import Draft202012Validator


SCHEMA_PATH = Path(__file__).resolve().parents[1] / "schemas" / "item_public.json"


def test_create_item_matches_response_schema(items_client):
    response = items_client.create_item({"title": "Contract check"})
    assert response.status_code == 200, f"Expected 200, got {response.status_code}"

    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    validator = Draft202012Validator(
        schema,
        format_checker=Draft202012Validator.FORMAT_CHECKER,
    )
    validator.validate(response.json())
