from uuid import uuid4

from fastapi.testclient import TestClient

from magnify_api.main import app

client = TestClient(app)


def _create_release(title: str) -> dict:
    response = client.post(
        "/api/v1/releases",
        json={
            "title": title,
            "release_type": "SINGLE",
            "release_date": "2026-11-20",
            "cover_url": "https://example.com/cover.jpg",
        },
    )
    assert response.status_code == 201
    release_id = response.json()["id"]
    # Seule une sortie publiée (pochette + au moins un morceau) peut être à la une.
    client.put(
        f"/api/v1/admin/releases/{release_id}/tracks",
        json=[{"title": "Intro", "duration_seconds": 95}],
    )
    published = client.post(f"/api/v1/admin/releases/{release_id}/publish")
    assert published.status_code == 200
    return published.json()


def test_admin_features_a_release(authenticated_admin):
    release = _create_release("Echo Urbain")
    assert release["is_featured"] is False

    response = client.put(f"/api/v1/releases/{release['id']}/featured")

    assert response.status_code == 200
    assert response.json()["is_featured"] is True

    featured = client.get("/api/v1/releases/featured")
    assert featured.status_code == 200
    assert featured.json()["id"] == release["id"]


def test_featuring_a_release_replaces_the_previous_one(authenticated_admin):
    first = _create_release("Première")
    second = _create_release("Seconde")
    client.put(f"/api/v1/releases/{first['id']}/featured")

    client.put(f"/api/v1/releases/{second['id']}/featured")

    assert client.get("/api/v1/releases/featured").json()["id"] == second["id"]
    assert client.get(f"/api/v1/releases/{first['id']}").json()["is_featured"] is False


def test_unfeature_release(authenticated_admin):
    release = _create_release("Echo")
    client.put(f"/api/v1/releases/{release['id']}/featured")

    response = client.delete(f"/api/v1/releases/{release['id']}/featured")

    assert response.status_code == 200
    assert response.json()["is_featured"] is False
    assert client.get("/api/v1/releases/featured").json() is None


def test_feature_unknown_release_returns_404(authenticated_admin):
    assert client.put(f"/api/v1/releases/{uuid4()}/featured").status_code == 404
    assert client.delete(f"/api/v1/releases/{uuid4()}/featured").status_code == 404


def test_featured_endpoint_is_public():
    response = client.get("/api/v1/releases/featured")

    assert response.status_code == 200


def test_artist_cannot_feature_release(authenticated_artist):
    response = client.put(f"/api/v1/releases/{uuid4()}/featured")

    assert response.status_code == 403


def test_featuring_requires_authentication():
    assert client.put(f"/api/v1/releases/{uuid4()}/featured").status_code == 401
