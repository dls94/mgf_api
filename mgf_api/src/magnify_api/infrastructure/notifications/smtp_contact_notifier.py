import asyncio
import smtplib
from email.message import EmailMessage

from magnify_api.infrastructure.config import SmtpSettings
from magnify_core.domain.models import ContactMessage


class SmtpContactNotifier:
    """Envoie un email au label à chaque message de contact (ex. OVH :
    ssl0.ovh.net, port 465 en SSL)."""

    def __init__(self, settings: SmtpSettings) -> None:
        self.settings = settings

    async def notify(self, message: ContactMessage) -> None:
        email = self.build_email(message)
        await asyncio.to_thread(self._send, email)

    def build_email(self, message: ContactMessage) -> EmailMessage:
        email = EmailMessage()
        subject = message.subject or "Nouveau message"
        email["Subject"] = f"[Contact Magnify] {subject}"
        email["From"] = self.settings.sender
        email["To"] = self.settings.recipient
        email["Reply-To"] = message.email
        email.set_content(
            f"De : {message.name} <{message.email}>\n"
            f"Objet : {message.subject or '-'}\n\n"
            f"{message.message}\n"
        )
        return email

    def _send(self, email: EmailMessage) -> None:
        settings = self.settings

        if settings.use_ssl:
            server: smtplib.SMTP = smtplib.SMTP_SSL(
                settings.host, settings.port, timeout=settings.timeout_seconds
            )
        else:
            server = smtplib.SMTP(
                settings.host, settings.port, timeout=settings.timeout_seconds
            )

        with server:
            if not settings.use_ssl:
                server.starttls()
            if settings.username:
                server.login(settings.username, settings.password or "")
            server.send_message(email)
