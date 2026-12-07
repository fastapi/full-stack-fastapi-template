# Items API Test Suite

This repository is a fork of the [Full Stack FastAPI Template](https://github.com/fastapi/full-stack-fastapi-template). The application is the system under test. My contribution is the Python API test suite in `qa/`.

## What the tests cover

- Create an item and read it back by ID, checking the saved title and description.
- Reject missing, null, empty, and oversized titles with HTTP 422 and check that the validation error points to `title`.
- Accept titles at the minimum and maximum lengths (1 and 255 characters) without truncating them.

The tests use pytest and Requests. Fixtures create a unique user for each test and delete it afterward. `ItemsClient` sends requests and logs the HTTP method, path, status, and response time. Assertions stay in the tests so the same client can handle both successful and expected error responses.

## Quick start

**Prerequisites:** Git, Python 3.11, and Docker with the Compose plugin. On Windows or macOS, start Docker Desktop first.

Clone this fork and run the following commands **from the repository root**, where `compose.yml` is located.

### 1. Start the local application

```sh
docker compose run --build --rm backend bash scripts/prestart.sh
docker compose up -d --wait backend
```

Open [Swagger UI](http://localhost:8000/docs) to verify that the API is reachable. The first build can take a few minutes.

### 2. Install dependencies and run the tests

Use the example values below only for the local test environment. `QA_MAIL` is a base address: each test adds a unique prefix and registers its own user. No existing QA account is required.

**Windows (PowerShell)**

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r qa/requirements.txt

$env:BASE_URL = "http://localhost:8000/api/v1"
$env:QA_MAIL = "qa@example.com"
$env:QA_PASSWORD = "LocalTestOnly123"

python -m pytest qa -v --ignore=qa/tests/ui
python -m pytest qa/tests/ui -v
```

**Linux or macOS (Bash/Zsh)**

```bash
python3.11 -m venv .venv
.venv/bin/python -m pip install -r qa/requirements.txt

export BASE_URL="http://localhost:8000/api/v1"
export QA_MAIL="qa@example.com"
export QA_PASSWORD="LocalTestOnly123"

python -m pytest qa -v --ignore=qa/tests/ui
python -m pytest qa/tests/ui -v
```

The pytest configuration in `qa/pytest.ini` enables live HTTP logs. No IDE-specific setup is required.

### 3. Stop the application

```sh
docker compose down
```

This stops the containers without deleting the local database volume.

## Troubleshooting

- **Swagger does not open:** run `docker compose ps -a` and `docker compose logs --tail 60 backend`.
- **A configuration variable is missing:** set `BASE_URL`, `QA_MAIL`, and `QA_PASSWORD` in the same terminal that runs pytest.
- **An import fails:** run the test command from the repository root and use the Python interpreter from `.venv`.