from fastapi.testclient import TestClient

from mocks.app import app, firmographics

client = TestClient(app)


def test_enrichment_is_deterministic():
    assert firmographics("harborpoint.example") == firmographics("harborpoint.example")


def test_free_mail_is_not_matched():
    assert firmographics("gmail.com")["matched"] is False


def test_clay_requires_token():
    assert client.post("/clay/enrich", json={"email": "a@b.example"}).status_code == 401


def test_slack_replies_in_plain_text():
    response = client.post("/slack/webhook", json={"text": "hi"})
    assert response.text == "ok"
