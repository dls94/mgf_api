from fastapi.testclient import TestClient

from magnify_api.main import app

ALLOWED_ORIGIN = "http://localhost:5173"


def test_preflight_from_frontend_origin_is_allowed():
    with TestClient(app) as client:
        response = client.options(
            "/api/v1/artists",
            headers={
                "Origin": ALLOWED_ORIGIN,
                "Access-Control-Request-Method": "GET",
            },
        )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN


def test_simple_request_from_frontend_origin_gets_cors_header():
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/artists",
            headers={"Origin": ALLOWED_ORIGIN},
        )

    assert response.headers["access-control-allow-origin"] == ALLOWED_ORIGIN


def test_unknown_origin_gets_no_cors_header():
    with TestClient(app) as client:
        response = client.get(
            "/api/v1/artists",
            headers={"Origin": "https://evil.example"},
        )

    assert "access-control-allow-origin" not in response.headers
