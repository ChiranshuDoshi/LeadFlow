"""Local stand-ins for Clay, HubSpot and Slack, so no paid account is needed.

The HubSpot route follows the shape of the CRM v3 batch upsert endpoint.
Failures can be triggered through the lead's email address:
  local part contains "flaky"  -> Clay returns 503 once, then succeeds
  local part contains "outage" -> HubSpot always returns 500
"""
import hashlib
import os

from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import PlainTextResponse

app = FastAPI(title="LeadFlow mocks")

CLAY_API_KEY = os.getenv("CLAY_API_KEY", "mock-clay-key")
HUBSPOT_TOKEN = os.getenv("HUBSPOT_TOKEN", "mock-hubspot-token")
FREE_MAIL = {"gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "icloud.com"}
FIRM_TYPES = ("ria", "broker_dealer", "family_office", "bank_trust", "other")

contacts: dict[str, dict] = {}
slack_messages: list[str] = []
flaky_seen: set[str] = set()


def _require(authorization: str | None, token: str) -> None:
    if authorization != f"Bearer {token}":
        raise HTTPException(401, "bad token")


def firmographics(domain: str) -> dict:
    """Same domain, same answer."""
    digest = hashlib.sha256(domain.encode()).digest()
    if domain in FREE_MAIL or digest[0] < 25:
        return {"matched": False, "firm_size": None, "aum_usd": None, "firm_type": None}
    exponent = 7 + 3.3 * int.from_bytes(digest[1:3], "big") / 65535
    return {
        "matched": True,
        "firm_size": max(2, int(10 ** (exponent - 7)) + digest[3] % 20),
        "aum_usd": round(10**exponent, -5),
        "firm_type": FIRM_TYPES[digest[4] % len(FIRM_TYPES)],
    }


@app.post("/clay/enrich")
def clay_enrich(body: dict, authorization: str | None = Header(default=None)) -> dict:
    _require(authorization, CLAY_API_KEY)
    local, _, domain = body.get("email", "").lower().partition("@")
    if "flaky" in local and body["email"] not in flaky_seen:
        flaky_seen.add(body["email"])
        raise HTTPException(503, "temporary enrichment failure")
    return firmographics(domain)


@app.post("/hubspot/crm/v3/objects/contacts/batch/upsert")
def hubspot_upsert(body: dict, authorization: str | None = Header(default=None)) -> dict:
    _require(authorization, HUBSPOT_TOKEN)
    results = []
    for item in body.get("inputs", []):
        email = item["id"].lower()
        if "outage" in email.split("@")[0]:
            raise HTTPException(500, "simulated HubSpot outage")
        is_new = email not in contacts
        record = contacts.setdefault(email, {"id": str(50001 + len(contacts)), "properties": {}})
        record["properties"].update(item.get("properties", {}))
        results.append({**record, "new": is_new})
    return {"status": "COMPLETE", "results": results}


@app.post("/slack/webhook", response_class=PlainTextResponse)
def slack_webhook(body: dict) -> str:
    """Like Slack, answers with a plain-text "ok"."""
    slack_messages.append(body.get("text", ""))
    return "ok"


@app.get("/_inspect")
def inspect() -> dict:
    return {"contacts": contacts, "slack_messages": slack_messages}


@app.post("/_reset")
def reset() -> dict:
    contacts.clear()
    slack_messages.clear()
    flaky_seen.clear()
    return {"ok": True}
