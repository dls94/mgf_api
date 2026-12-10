from uuid import uuid4

from fastapi.testclient import TestClient

from magnify_api.main import app

client = TestClient(app)

PAYLOAD = {
    "guest_name": "Jane Doe",
    "youtube_url": "https://youtu.be/dQw4w9WgXcQ",
    "title": "Session acoustique",
    "description": "Un live intimiste.",
    "recorded_on": "2026-06-01",
}


def _create(**overrides) -> dict:
    response = client.post("/api/v1/admin/moments", json={**PAYLOAD, **overrides})
    assert response.status_code == 201, response.text
    return response.json()


def test_admin_creates_moment_as_draft(authenticated_admin):
    data = _create()

    assert data["guest_name"] == "Jane Doe"
    assert data["youtube_url"] == "https://youtu.be/dQw4w9WgXcQ"
    assert data["youtube_video_id"] == "dQw4w9WgXcQ"
    assert data["thumbnail_url"] == "https://i.ytimg.com/vi/dQw4w9WgXcQ/hqdefault.jpg"
    assert data["recorded_on"] == "2026-06-01"
    assert data["is_published"] is False


def test_create_moment_rejects_non_youtube_link(authenticated_admin):
    response = client.post(
        "/api/v1/admin/moments",
        json={**PAYLOAD, "youtube_url": "https://vimeo.com/1"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Le lien YouTube n'est pas valide."


def test_draft_moment_is_hidden_until_published(authenticated_admin):
    moment = _create(guest_name=f"Invité {uuid4()}")

    assert moment["id"] not in [m["id"] for m in client.get("/api/v1/moments").json()]

    response = client.post(f"/api/v1/admin/moments/{moment['id']}/publish")
    assert response.status_code == 200
    assert response.json()["is_published"] is True
    assert moment["id"] in [m["id"] for m in client.get("/api/v1/moments").json()]

    response = client.post(f"/api/v1/admin/moments/{moment['id']}/unpublish")
    assert response.status_code == 200
    assert moment["id"] not in [m["id"] for m in client.get("/api/v1/moments").json()]


def test_publish_twice_is_a_conflict(authenticated_admin):
    moment = _create()
    client.post(f"/api/v1/admin/moments/{moment['id']}/publish")

    response = client.post(f"/api/v1/admin/moments/{moment['id']}/publish")

    assert response.status_code == 409


def test_admin_lists_drafts_too(authenticated_admin):
    moment = _create()

    ids = [m["id"] for m in client.get("/api/v1/admin/moments").json()]

    assert moment["id"] in ids
    assert client.get(f"/api/v1/admin/moments/{moment['id']}").status_code == 200


def test_patch_updates_and_clears_fields(authenticated_admin):
    moment = _create()

    response = client.patch(
        f"/api/v1/admin/moments/{moment['id']}",
        json={"guest_name": "John", "title": None, "recorded_on": None},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["guest_name"] == "John"
    assert data["title"] is None
    assert data["recorded_on"] is None
    assert data["description"] == "Un live intimiste."


def test_patch_rejects_invalid_link(authenticated_admin):
    moment = _create()

    response = client.patch(
        f"/api/v1/admin/moments/{moment['id']}", json={"youtube_url": "x"}
    )

    assert response.status_code == 400


def test_delete_moment(authenticated_admin):
    moment = _create()

    assert client.delete(f"/api/v1/admin/moments/{moment['id']}").status_code == 204
    assert client.delete(f"/api/v1/admin/moments/{moment['id']}").status_code == 404
    assert client.get(f"/api/v1/admin/moments/{moment['id']}").status_code == 404


def test_admin_routes_require_admin(authenticated_artist):
    assert client.get("/api/v1/admin/moments").status_code == 403
    assert client.post("/api/v1/admin/moments", json=PAYLOAD).status_code == 403


def test_admin_routes_require_login():
    assert client.get("/api/v1/admin/moments").status_code == 401
