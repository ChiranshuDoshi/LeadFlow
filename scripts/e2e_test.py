"""End-to-end checks against the running stack.

    python3 scripts/e2e_test.py
"""
import sys
import time
import uuid

from client import MOCKS, N8N, call

failures = []


def check(label: str, condition: bool, detail: object = "") -> None:
    print(("PASS " if condition else "FAIL ") + label + ("" if condition else f"  -> {detail}"))
    if not condition:
        failures.append(label)


def submit(**overrides) -> tuple[int, dict]:
    run = uuid.uuid4().hex[:8]
    body = {
        "submission_id": f"e2e-{run}",
        "email": f"dana.{run}@harborpoint.example",
        "first_name": "Dana",
        "last_name": "Reyes",
        "company": "Harbor Point Wealth",
        "source": "demo_request",
        "region": "northeast",
    } | overrides
    return call("POST", f"{N8N}/webhook/lead", body)


call("POST", f"{MOCKS}/_reset")
run = uuid.uuid4().hex[:8]

email = f"dana.{run}@harborpoint.example"
status, body = submit(submission_id=f"ok-{run}", email=email)
check("lead is handed off", status == 200 and body.get("status") == "handed_off", (status, body))
_, seen = call("GET", f"{MOCKS}/_inspect")
check("contact reaches HubSpot with an owner",
      seen["contacts"].get(email, {}).get("properties", {}).get("hubspot_owner_id") is not None, seen)
check("handoff is posted to Slack",
      any("Dana Reyes" in m for m in seen["slack_messages"]), seen["slack_messages"])

status, body = submit(submission_id=f"ok-{run}", email=email)
check("duplicate submission is ignored", body.get("status") == "duplicate", (status, body))

status, body = submit(email="not-an-email")
check("invalid submission gets 422", status == 422, (status, body))

status, body = submit(email=f"flaky.{run}@harborpoint.example")
check("one Clay failure is retried", body.get("status") == "handed_off", (status, body))

status, body = call("POST", f"{N8N}/webhook/hubspot-stage", {"email": email, "stage": "converted"})
check("stage change marks conversion", body.get("status") == "converted", (status, body))

status, body = submit(email=f"outage.{run}@harborpoint.example")
check("HubSpot outage fails the run", status >= 500, (status, body))
for _ in range(20):
    _, seen = call("GET", f"{MOCKS}/_inspect")
    if any("failed at HubSpot upsert" in m for m in seen["slack_messages"]):
        break
    time.sleep(1)
check("error handler alerts Slack",
      any("failed at HubSpot upsert" in m for m in seen["slack_messages"]), seen["slack_messages"])

print(f"\n{len(failures)} failure(s)")
sys.exit(1 if failures else 0)
