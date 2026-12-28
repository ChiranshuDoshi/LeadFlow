"""Small stdlib HTTP helper shared by the scripts."""
import json
import os
import urllib.error
import urllib.request

N8N = os.getenv("N8N_URL", "http://localhost:5678")
MOCKS = os.getenv("MOCKS_URL", "http://localhost:9000")


def call(method: str, url: str, body: dict | None = None) -> tuple[int, dict]:
    request = urllib.request.Request(
        url,
        method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            status, raw = response.status, response.read()
    except urllib.error.HTTPError as error:
        status, raw = error.code, error.read()
    try:
        return status, json.loads(raw or b"{}")
    except json.JSONDecodeError:
        return status, {"raw": raw.decode(errors="replace")}
