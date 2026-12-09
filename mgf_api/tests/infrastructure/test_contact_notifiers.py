from typing import ClassVar

import pytest

from magnify_api.infrastructure.config import SmtpSettings, get_smtp_settings
from magnify_api.infrastructure.database.dependencies import get_contact_notifier
from magnify_api.infrastructure.notifications import (
    LoggingContactNotifier,
    SmtpContactNotifier,
    smtp_contact_notifier,
)
from magnify_core.domain.models import ContactMessage

SETTINGS = SmtpSettings(
    host="ssl0.ovh.net",
    port=465,
    username="contact@magnifymusic.fr",
    password="mot-de-passe",
    sender="contact@magnifymusic.fr",
    recipient="label@magnifymusic.fr",
)


def make_message() -> ContactMessage:
    return ContactMessage(
        name="Alice",
        email="alice@example.com",
        subject="Booking",
        message="Bonjour !",
    )


class FakeSmtp:
    instances: ClassVar[list["FakeSmtp"]] = []

    def __init__(self, host, port, timeout):
        self.host, self.port = host, port
        self.logged_in_as = None
        self.sent = []
        self.started_tls = False
        FakeSmtp.instances.append(self)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def starttls(self):
        self.started_tls = True

    def login(self, username, password):
        self.logged_in_as = (username, password)

    def send_message(self, email):
        self.sent.append(email)


@pytest.fixture
def fake_smtp(monkeypatch):
    FakeSmtp.instances = []
    monkeypatch.setattr(smtp_contact_notifier.smtplib, "SMTP_SSL", FakeSmtp)
    monkeypatch.setattr(smtp_contact_notifier.smtplib, "SMTP", FakeSmtp)
    return FakeSmtp


def test_build_email_replies_to_visitor():
    email = SmtpContactNotifier(SETTINGS).build_email(make_message())

    assert email["To"] == "label@magnifymusic.fr"
    assert email["From"] == "contact@magnifymusic.fr"
    assert email["Reply-To"] == "alice@example.com"
    assert email["Subject"] == "[Contact Magnify] Booking"
    assert "Bonjour !" in email.get_content()


async def test_smtp_notifier_sends_over_ssl(fake_smtp):
    await SmtpContactNotifier(SETTINGS).notify(make_message())

    [server] = fake_smtp.instances
    assert (server.host, server.port) == ("ssl0.ovh.net", 465)
    assert server.logged_in_as == ("contact@magnifymusic.fr", "mot-de-passe")
    assert server.started_tls is False
    assert len(server.sent) == 1


async def test_smtp_notifier_uses_starttls_without_ssl(fake_smtp):
    settings = SmtpSettings(**{**SETTINGS.__dict__, "use_ssl": False, "port": 587})

    await SmtpContactNotifier(settings).notify(make_message())

    assert fake_smtp.instances[0].started_tls is True


def test_no_smtp_host_means_logging_notifier(monkeypatch):
    monkeypatch.delenv("SMTP_HOST", raising=False)

    assert get_smtp_settings() is None
    assert isinstance(get_contact_notifier(), LoggingContactNotifier)


def test_smtp_settings_from_env(monkeypatch):
    monkeypatch.setenv("SMTP_HOST", "ssl0.ovh.net")
    monkeypatch.setenv("SMTP_USERNAME", "contact@magnifymusic.fr")
    monkeypatch.setenv("SMTP_PASSWORD", "secret")
    monkeypatch.delenv("SMTP_PORT", raising=False)
    monkeypatch.delenv("SMTP_USE_SSL", raising=False)
    monkeypatch.delenv("CONTACT_EMAIL_FROM", raising=False)
    monkeypatch.setenv("CONTACT_EMAIL_TO", "label@magnifymusic.fr")

    settings = get_smtp_settings()

    assert settings.port == 465
    assert settings.use_ssl is True
    assert settings.sender == "contact@magnifymusic.fr"
    assert settings.recipient == "label@magnifymusic.fr"
    assert isinstance(get_contact_notifier(), SmtpContactNotifier)


async def test_logging_notifier_does_not_fail():
    await LoggingContactNotifier().notify(make_message())
