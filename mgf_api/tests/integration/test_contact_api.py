from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from magnify_api.infrastructure.database.dependencies import get_contact_notifier
from magnify_api.main import app
from magnify_core.domain.models import ContactMessage

client = TestClient(app)


class RecordingNotifier:
    def __init__(self) -> None:
        self.notified: list[ContactMessage] = []

    async def notify(self, message: ContactMessage) -> None:
        self.notified.append(message)


@pytest.fixture
def notifier():
    recording = RecordingNotifier()
    app.dependency_overrides[get_contact_notifier] = lambda: recording

    yield recording

    app.dependency_overrides.pop(get_contact_notifier, None)


def _payload(**overrides) -> dict:
    return {
        "name": "Alice",
        "email": "alice@example.com",
        "subject": "Booking",
        "message": f"Bonjour, je souhaite booker un artiste. {uuid4()}",
        **overrides,
    }


def test_visitor_sends_contact_message(notifier):
    response = client.post("/api/v1/contact", json=_payload())

    assert response.status_code == 202
    assert response.json() == {"detail": "Message envoyé."}
    assert len(notifier.notified) == 1
    assert notifier.notified[0].email == "alice@example.com"


def test_contact_rejects_invalid_email(notifier):
    response = client.post("/api/v1/contact", json=_payload(email="pas-un-email"))

    assert response.status_code == 422
    assert notifier.notified == []


def test_contact_rejects_blank_message(notifier):
    response = client.post("/api/v1/contact", json=_payload(message="   "))

    assert response.status_code == 400
    assert response.json()["detail"] == "Le message est obligatoire."


def test_contact_rejects_too_long_message(notifier):
    response = client.post("/api/v1/contact", json=_payload(message="a" * 5001))

    assert response.status_code == 422


def test_honeypot_silently_drops_spam(notifier, authenticated_admin):
    payload = _payload(website="http://spam.example.com")

    response = client.post("/api/v1/contact", json=payload)

    assert response.status_code == 202
    assert notifier.notified == []
    messages = client.get("/api/v1/admin/contact-messages").json()
    assert payload["message"] not in [item["message"] for item in messages]


def test_admin_reads_contact_messages(notifier, authenticated_admin):
    payload = _payload()
    client.post("/api/v1/contact", json=payload)

    listing = client.get("/api/v1/admin/contact-messages")
    assert listing.status_code == 200
    stored = next(
        item for item in listing.json() if item["message"] == payload["message"]
    )
    assert stored["name"] == "Alice"
    assert stored["subject"] == "Booking"
    assert stored["is_read"] is False

    detail = client.get(f"/api/v1/admin/contact-messages/{stored['id']}")
    assert detail.status_code == 200

    read = client.post(f"/api/v1/admin/contact-messages/{stored['id']}/read")
    assert read.status_code == 200
    assert read.json()["is_read"] is True

    deleted = client.delete(f"/api/v1/admin/contact-messages/{stored['id']}")
    assert deleted.status_code == 204
    assert (
        client.get(f"/api/v1/admin/contact-messages/{stored['id']}").status_code
        == 404
    )


def test_unknown_contact_message_returns_404(authenticated_admin):
    unknown = uuid4()

    assert client.get(f"/api/v1/admin/contact-messages/{unknown}").status_code == 404
    assert (
        client.post(f"/api/v1/admin/contact-messages/{unknown}/read").status_code
        == 404
    )
    assert (
        client.delete(f"/api/v1/admin/contact-messages/{unknown}").status_code == 404
    )


def test_contact_messages_require_admin(authenticated_artist):
    assert client.get("/api/v1/admin/contact-messages").status_code == 403


def test_contact_messages_require_authentication():
    assert client.get("/api/v1/admin/contact-messages").status_code == 401
