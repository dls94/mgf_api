from magnify_api.infrastructure.config import get_cors_allowed_origins


def test_cors_origins_default_to_vite_dev_server(monkeypatch):
    monkeypatch.delenv("CORS_ALLOWED_ORIGINS", raising=False)

    assert get_cors_allowed_origins() == ["http://localhost:5173"]


def test_cors_origins_are_read_from_environment(monkeypatch):
    monkeypatch.setenv(
        "CORS_ALLOWED_ORIGINS",
        "https://magnify.music, https://www.magnify.music",
    )

    assert get_cors_allowed_origins() == [
        "https://magnify.music",
        "https://www.magnify.music",
    ]


def test_cors_origins_ignore_empty_entries(monkeypatch):
    monkeypatch.setenv("CORS_ALLOWED_ORIGINS", "https://magnify.music,, ")

    assert get_cors_allowed_origins() == ["https://magnify.music"]
