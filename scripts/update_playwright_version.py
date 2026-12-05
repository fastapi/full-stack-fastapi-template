"""Keep the Playwright Docker image version in sync with the frontend dependency."""

import json
import re
from pathlib import Path


def main() -> None:
    package = json.loads(Path("frontend/package.json").read_text())
    version = package["devDependencies"]["@playwright/test"]
    if not isinstance(version, str) or not re.fullmatch(
        r"[0-9]+\.[0-9]+\.[0-9]+", version
    ):
        raise SystemExit("@playwright/test must be pinned to an exact X.Y.Z version")

    dockerfile = Path("frontend/Dockerfile.playwright")
    content = dockerfile.read_text()
    updated_content, count = re.subn(
        r"(?m)^FROM mcr\.microsoft\.com/playwright:v[0-9]+\.[0-9]+\.[0-9]+-([a-z]+)$",
        rf"FROM mcr.microsoft.com/playwright:v{version}-\g<1>",
        content,
    )
    if count != 1:
        raise SystemExit("Expected exactly one versioned `Playwright FROM` line")

    if updated_content != content:
        dockerfile.write_text(updated_content)
        print(f"Updated Playwright Docker image to {version}")


if __name__ == "__main__":
    main()
