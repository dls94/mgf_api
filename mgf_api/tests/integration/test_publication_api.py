"""Publication des sorties et des événements, et routes back-office associées."""

from datetime import UTC, datetime, timedelta

from fastapi.testclient import TestClient

from magnify_api.main import app

client = TestClient(app)

UNKNOWN_ID = "00000000-0000-0000-0000-000000000000"


def _create_release(title: str = "Echo Urbain", cover: bool = True) -> dict:
    payload = {"title": title, "release_type": "SINGLE", "release_date": "2026-11-20"}
    if cover:
        payload["cover_url"] = "https://example.com/cover.jpg"
    response = client.post("/api/v1/releases", json=payload)
    assert response.status_code == 201
    return response.json()


def _set_tracks(release_id: str, tracks: list[dict]):
    return client.put(f"/api/v1/admin/releases/{release_id}/tracks", json=tracks)


def _create_event(title: str = "Concert", days: int = 10) -> dict:
    response = client.post(
        "/api/v1/events",
        json={
            "title": title,
            "description": "Description",
            "event_type": "CONCERT",
            "event_date": (datetime.now(UTC) + timedelta(days=days)).isoformat(),
        },
    )
    assert response.status_code == 201
    return response.json()


# --- Sorties -----------------------------------------------------------------


def test_new_release_is_a_draft_hidden_from_public(authenticated_admin):
    release = _create_release()

    assert release["is_published"] is False
    assert release["tracks"] == []
    public_ids = {item["id"] for item in client.get("/api/v1/releases").json()}
    assert release["id"] not in public_ids
    assert client.get(f"/api/v1/releases/{release['id']}").status_code == 404


def test_admin_lists_and_gets_draft_releases(authenticated_admin):
    release = _create_release()

    admin_ids = {item["id"] for item in client.get("/api/v1/admin/releases").json()}
    detail = client.get(f"/api/v1/admin/releases/{release['id']}")

    assert release["id"] in admin_ids
    assert detail.status_code == 200
    assert detail.json()["title"] == "Echo Urbain"


def test_admin_get_unknown_release_returns_404(authenticated_admin):
    assert client.get(f"/api/v1/admin/releases/{UNKNOWN_ID}").status_code == 404


def test_admin_replaces_release_tracks(authenticated_admin):
    release = _create_release()

    response = _set_tracks(
        release["id"],
        [
            {"title": "Intro", "duration_seconds": 95},
            {"title": "Echo", "duration_seconds": 210, "isrc": "FRXXX2600001"},
        ],
    )

    assert response.status_code == 200
    assert response.json()["tracks"] == [
        {"track_number": 1, "title": "Intro", "duration_seconds": 95, "isrc": None},
        {"track_number": 2, "title": "Echo", "duration_seconds": 210, "isrc": "FRXXX2600001"},
    ]
    stored = client.get(f"/api/v1/admin/releases/{release['id']}").json()
    assert [track["title"] for track in stored["tracks"]] == ["Intro", "Echo"]

    # Réécrire la liste remplace bien les anciens morceaux.
    response = _set_tracks(release["id"], [{"title": "Outro", "duration_seconds": 60}])
    assert [track["title"] for track in response.json()["tracks"]] == ["Outro"]


def test_replace_tracks_rejects_invalid_duration(authenticated_admin):
    release = _create_release()

    response = _set_tracks(release["id"], [{"title": "Intro", "duration_seconds": 0}])

    assert response.status_code == 422


def test_replace_tracks_of_unknown_release_returns_404(authenticated_admin):
    assert _set_tracks(UNKNOWN_ID, []).status_code == 404


def test_publish_release_makes_it_public(authenticated_admin):
    release = _create_release()
    _set_tracks(release["id"], [{"title": "Intro", "duration_seconds": 95}])

    response = client.post(f"/api/v1/admin/releases/{release['id']}/publish")

    assert response.status_code == 200
    assert response.json()["is_published"] is True
    public_ids = {item["id"] for item in client.get("/api/v1/releases").json()}
    assert release["id"] in public_ids
    public = client.get(f"/api/v1/releases/{release['id']}").json()
    assert public["tracks"][0]["title"] == "Intro"


def test_publish_release_without_tracks_is_refused(authenticated_admin):
    release = _create_release()

    response = client.post(f"/api/v1/admin/releases/{release['id']}/publish")

    assert response.status_code == 409
    assert "pochette" in response.json()["detail"]


def test_unpublish_release_hides_it_and_removes_it_from_featured(authenticated_admin):
    release = _create_release()
    _set_tracks(release["id"], [{"title": "Intro", "duration_seconds": 95}])
    client.post(f"/api/v1/admin/releases/{release['id']}/publish")
    client.put(f"/api/v1/releases/{release['id']}/featured")

    response = client.post(f"/api/v1/admin/releases/{release['id']}/unpublish")

    assert response.status_code == 200
    assert response.json()["is_published"] is False
    assert response.json()["is_featured"] is False
    assert client.get(f"/api/v1/releases/{release['id']}").status_code == 404


def test_unpublish_draft_release_is_refused(authenticated_admin):
    release = _create_release()

    response = client.post(f"/api/v1/admin/releases/{release['id']}/unpublish")

    assert response.status_code == 409


def test_featuring_a_draft_release_is_refused(authenticated_admin):
    release = _create_release()

    response = client.put(f"/api/v1/releases/{release['id']}/featured")

    assert response.status_code == 409


def test_publication_of_unknown_release_returns_404(authenticated_admin):
    assert client.post(f"/api/v1/admin/releases/{UNKNOWN_ID}/publish").status_code == 404
    assert client.post(f"/api/v1/admin/releases/{UNKNOWN_ID}/unpublish").status_code == 404


# --- Événements --------------------------------------------------------------


def test_new_event_is_a_draft_hidden_from_public(authenticated_admin):
    event = _create_event()

    assert event["is_published"] is False
    assert event["id"] not in {item["id"] for item in client.get("/api/v1/events").json()}
    upcoming = client.get("/api/v1/events/upcoming").json()
    assert event["id"] not in {item["id"] for item in upcoming}
    assert client.get(f"/api/v1/events/{event['id']}").status_code == 404


def test_admin_lists_and_gets_draft_events(authenticated_admin):
    event = _create_event()

    admin_ids = {item["id"] for item in client.get("/api/v1/admin/events").json()}

    assert event["id"] in admin_ids
    assert client.get(f"/api/v1/admin/events/{event['id']}").status_code == 200
    assert client.get(f"/api/v1/admin/events/{UNKNOWN_ID}").status_code == 404


def test_publish_and_unpublish_event(authenticated_admin):
    event = _create_event()

    published = client.post(f"/api/v1/admin/events/{event['id']}/publish")

    assert published.status_code == 200
    assert published.json()["is_published"] is True
    assert event["id"] in {item["id"] for item in client.get("/api/v1/events/upcoming").json()}
    assert client.get(f"/api/v1/events/{event['id']}").status_code == 200

    unpublished = client.post(f"/api/v1/admin/events/{event['id']}/unpublish")

    assert unpublished.status_code == 200
    assert unpublished.json()["is_published"] is False
    assert client.get(f"/api/v1/events/{event['id']}").status_code == 404


def test_publish_event_twice_is_refused(authenticated_admin):
    event = _create_event()
    client.post(f"/api/v1/admin/events/{event['id']}/publish")

    assert client.post(f"/api/v1/admin/events/{event['id']}/publish").status_code == 409


def test_publication_of_unknown_event_returns_404(authenticated_admin):
    assert client.post(f"/api/v1/admin/events/{UNKNOWN_ID}/publish").status_code == 404
    assert client.post(f"/api/v1/admin/events/{UNKNOWN_ID}/unpublish").status_code == 404


# --- Droits ------------------------------------------------------------------


def test_admin_publication_routes_are_reserved_to_admins(authenticated_artist):
    for method, path in [
        ("get", "/api/v1/admin/releases"),
        ("get", f"/api/v1/admin/releases/{UNKNOWN_ID}"),
        ("post", f"/api/v1/admin/releases/{UNKNOWN_ID}/publish"),
        ("post", f"/api/v1/admin/releases/{UNKNOWN_ID}/unpublish"),
        ("put", f"/api/v1/admin/releases/{UNKNOWN_ID}/tracks"),
        ("get", "/api/v1/admin/events"),
        ("get", f"/api/v1/admin/events/{UNKNOWN_ID}"),
        ("post", f"/api/v1/admin/events/{UNKNOWN_ID}/publish"),
        ("post", f"/api/v1/admin/events/{UNKNOWN_ID}/unpublish"),
    ]:
        kwargs = {"json": []} if method == "put" else {}
        response = getattr(client, method)(path, **kwargs)
        assert response.status_code == 403, path


def test_admin_publication_routes_require_authentication():
    assert client.get("/api/v1/admin/releases").status_code == 401
    assert client.get("/api/v1/admin/events").status_code == 401
