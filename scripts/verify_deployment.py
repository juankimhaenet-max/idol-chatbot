"""Verify the public endpoint from the Actions runner, without sending credentials."""

import json
import os
import time
from datetime import datetime
from http.client import HTTPException
from urllib.request import urlopen


def fetch(url: str) -> dict:
    with urlopen(url, timeout=5) as response:
        if response.status != 200 or response.url != url:
            raise ValueError("Unexpected HTTP response")
        data = json.load(response)
    if not isinstance(data, dict):
        raise ValueError("Expected JSON object")
    return data


def verify(base: str, expected: str) -> None:
    if fetch(base + "/health").get("status") != "ok":
        raise ValueError("Unhealthy service")
    version = fetch(base + "/version")
    if version.get("git_sha") != expected:
        raise ValueError("Deployment SHA mismatch")
    timestamp = datetime.fromisoformat(version["deployed_at"])
    if timestamp.tzinfo is None:
        raise ValueError("Missing deployment time zone")
    print(f"Verified public deployment {expected} at {timestamp.isoformat()}")


if __name__ == "__main__":
    for attempt in range(1, 13):
        try:
            verify(f"http://{os.environ['VM_HOST']}:8001", os.environ["GITHUB_SHA"])
            break
        except (OSError, HTTPException, ValueError, KeyError, TypeError) as error:
            print(f"Attempt {attempt}/12 failed: {type(error).__name__}")
            if attempt == 12:
                raise SystemExit("Public deployment verification failed") from None
            time.sleep(5)
