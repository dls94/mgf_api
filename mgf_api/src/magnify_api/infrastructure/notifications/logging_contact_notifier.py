import logging

from magnify_core.domain.models import ContactMessage

logger = logging.getLogger(__name__)


class LoggingContactNotifier:
    """Notifieur par défaut quand aucun serveur SMTP n'est configuré.

    Le message reste consultable dans le back-office ; on se contente de le
    journaliser.
    """

    async def notify(self, message: ContactMessage) -> None:
        logger.info(
            "Nouveau message de contact %s de %s (SMTP non configuré).",
            message.id,
            message.email,
        )
