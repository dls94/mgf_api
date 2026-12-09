import pytest

from magnify_api.infrastructure.config import check_production_settings

STRONG_SECRET = "x" * 48


@pytest.fixture
def production_env(monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("JWT_SECRET_KEY", STRONG_SECRET)
    monkeypatch.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://magnifymusic.fr")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@db/magnify")
    return monkeypatch


def test_valid_production_settings_pass(production_env):
    check_production_settings()


def test_checks_are_skipped_outside_production(monkeypatch):
    monkeypatch.setenv("APP_ENV", "development")
    monkeypatch.setenv("JWT_SECRET_KEY", "court")
    monkeypatch.delenv("CORS_ALLOWED_ORIGINS", raising=False)

    check_production_settings()


def test_production_rejects_short_jwt_secret(production_env):
    production_env.setenv("JWT_SECRET_KEY", "secret")

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY doit faire au moins 32"):
        check_production_settings()


def test_production_rejects_missing_jwt_secret(production_env):
    production_env.delenv("JWT_SECRET_KEY")

    with pytest.raises(RuntimeError, match="JWT_SECRET_KEY"):
        check_production_settings()


def test_production_requires_explicit_cors_origins(production_env):
    production_env.delenv("CORS_ALLOWED_ORIGINS")

    with pytest.raises(RuntimeError, match="CORS_ALLOWED_ORIGINS est obligatoire"):
        check_production_settings()


@pytest.mark.parametrize("origin", ["*", "http://localhost:5173", "http://127.0.0.1"])
def test_production_rejects_unsafe_cors_origins(production_env, origin):
    production_env.setenv("CORS_ALLOWED_ORIGINS", f"https://magnifymusic.fr,{origin}")

    with pytest.raises(RuntimeError, match="Origine CORS interdite"):
        check_production_settings()


def test_production_rejects_invalid_token_lifetime(production_env):
    production_env.setenv("ACCESS_TOKEN_EXPIRE_MINUTES", "0")

    with pytest.raises(RuntimeError, match="ACCESS_TOKEN_EXPIRE_MINUTES"):
        check_production_settings()
