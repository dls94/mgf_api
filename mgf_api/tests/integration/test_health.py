from fastapi.testclient import TestClient

from magnify_api.main import app


def test_health_endpoint_reports_ok():
    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
