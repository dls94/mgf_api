import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()

PRODUCTION = "production"
MIN_PRODUCTION_JWT_SECRET_LENGTH = 32


class Settings:
    def __init__(self) -> None:
        self.jwt_secret_key = os.getenv("JWT_SECRET_KEY")

        if not self.jwt_secret_key:
            raise ValueError("JWT_SECRET_KEY est obligatoire.")

        expiration = os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES")

        if not expiration:
            raise ValueError("ACCESS_TOKEN_EXPIRE_MINUTES est obligatoire.")

        try:
            self.access_token_expire_minutes = int(expiration)
        except ValueError as exc:
            raise ValueError(
                "ACCESS_TOKEN_EXPIRE_MINUTES doit être un entier."
            ) from exc

        if self.access_token_expire_minutes <= 0:
            raise ValueError(
                "ACCESS_TOKEN_EXPIRE_MINUTES doit être positif."
            )

DEFAULT_CORS_ALLOWED_ORIGINS = ["http://localhost:5173"]


def get_app_env() -> str:
    """Environnement d'exécution (APP_ENV) : development par défaut."""
    return os.getenv("APP_ENV", "development").strip().lower()


def is_production() -> bool:
    return get_app_env() == PRODUCTION


def get_cors_allowed_origins() -> list[str]:
    """Origines autorisées à appeler l'API depuis un navigateur.

    Lues dans CORS_ALLOWED_ORIGINS (séparées par des virgules). Par défaut,
    le serveur de développement Vite du front.
    """
    raw_origins = os.getenv("CORS_ALLOWED_ORIGINS")

    if raw_origins is None:
        return list(DEFAULT_CORS_ALLOWED_ORIGINS)

    return [origin.strip() for origin in raw_origins.split(",") if origin.strip()]


def check_production_settings() -> None:
    """Refuse de démarrer en production avec une configuration dangereuse.

    Ne fait rien hors production (APP_ENV != production).
    """
    if not is_production():
        return

    errors: list[str] = []

    jwt_secret = os.getenv("JWT_SECRET_KEY") or ""
    if len(jwt_secret) < MIN_PRODUCTION_JWT_SECRET_LENGTH:
        errors.append(
            "JWT_SECRET_KEY doit faire au moins "
            f"{MIN_PRODUCTION_JWT_SECRET_LENGTH} caractères en production."
        )

    if not os.getenv("CORS_ALLOWED_ORIGINS"):
        errors.append("CORS_ALLOWED_ORIGINS est obligatoire en production.")
    else:
        for origin in get_cors_allowed_origins():
            if origin == "*" or "localhost" in origin or "127.0.0.1" in origin:
                errors.append(
                    f"Origine CORS interdite en production : {origin}"
                )

    if not os.getenv("DATABASE_URL"):
        errors.append("DATABASE_URL est obligatoire en production.")

    try:
        Settings()
    except ValueError as exc:
        errors.append(str(exc))

    if errors:
        raise RuntimeError(
            "Configuration de production invalide :\n- " + "\n- ".join(errors)
        )


@dataclass(frozen=True)
class SmtpSettings:
    host: str
    port: int
    username: str | None
    password: str | None
    sender: str
    recipient: str
    use_ssl: bool = True
    timeout_seconds: float = 10.0


def get_smtp_settings() -> SmtpSettings | None:
    """Paramètres SMTP pour notifier le label des messages de contact.

    Renvoie None si SMTP_HOST n'est pas défini : les messages sont alors
    seulement enregistrés (consultables dans le back-office).
    """
    host = os.getenv("SMTP_HOST")

    if not host:
        return None

    username = os.getenv("SMTP_USERNAME") or None
    sender = os.getenv("CONTACT_EMAIL_FROM") or username
    recipient = os.getenv("CONTACT_EMAIL_TO") or sender

    if not sender or not recipient:
        raise ValueError(
            "CONTACT_EMAIL_FROM (ou SMTP_USERNAME) et CONTACT_EMAIL_TO sont "
            "obligatoires quand SMTP_HOST est défini."
        )

    use_ssl = os.getenv("SMTP_USE_SSL", "true").strip().lower() in {"1", "true", "yes"}

    return SmtpSettings(
        host=host,
        port=int(os.getenv("SMTP_PORT", "465" if use_ssl else "587")),
        username=username,
        password=os.getenv("SMTP_PASSWORD") or None,
        sender=sender,
        recipient=recipient,
        use_ssl=use_ssl,
    )
