from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from magnify_api.infrastructure.database.connection import AsyncSessionLocal
from magnify_api.infrastructure.database.repositories.artist_repository import (
    ArtistRepository,
)
from magnify_api.infrastructure.database.repositories.event_repository import (
    EventRepository,
)
from magnify_api.infrastructure.security.dependencies import get_authenticated_user
from magnify_api.main import app
from magnify_core.domain.models import Artist, Event, EventType, User, UserRole

client = TestClient(app)

@pytest.fixture
def authenticated_admin():
    admin = User(
        email=f"admin-{uuid4()}@magnify.music",
        password_hash="hashed-password",
        role=UserRole.ADMIN,
    )

    async def fake_authenticated_user() -> User:
        return admin

    app.dependency_overrides[get_authenticated_user] = fake_authenticated_user

    yield admin

    app.dependency_overrides.clear()


def test_create_event(authenticated_admin):
    response = client.post(
        "/api/v1/events",
        json={
            "title": "Concert Magnify",
            "description": "Un concert Magnify Music.",
            "event_type": "CONCERT",
            "event_date": "2026-10-15T20:00:00Z",
            "venue_name": "La Cigale",
            "city": "Paris",
            "ticket_url": "https://example.com/tickets",
        },
    )

    assert response.status_code == 201

    data = response.json()

    assert data["title"] == "Concert Magnify"
    assert data["description"] == "Un concert Magnify Music."
    assert data["event_type"] == "CONCERT"
    assert data["venue_name"] == "La Cigale"
    assert data["city"] == "Paris"
    assert data["is_published"] is False
    assert "id" in data


def test_create_event_rejects_blank_title(authenticated_admin):
    response = client.post(
        "/api/v1/events",
        json={
            "title": "   ",
            "description": "Description",
            "event_type": "CONCERT",
            "event_date": "2026-10-15T20:00:00Z",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Le titre de l'événement est obligatoire."


def test_create_event_rejects_naive_datetime(authenticated_admin):
    response = client.post(
        "/api/v1/events",
        json={
            "title": "Concert Magnify",
            "description": "Description",
            "event_type": "CONCERT",
            "event_date": "2026-10-15T20:00:00",
        },
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "La date doit être timezone-aware."


def test_get_event(authenticated_admin):
    create_response = client.post(
        "/api/v1/events",
        json={
            "title": "Event à récupérer",
            "description": "Description",
            "event_type": "CONCERT",
            "event_date": "2026-10-20T20:00:00Z",
        },
    )

    event_id = create_response.json()["id"]
    client.post(f"/api/v1/admin/events/{event_id}/publish")

    response = client.get(f"/api/v1/events/{event_id}")

    assert response.status_code == 200
    assert response.json()["id"] == event_id
    assert response.json()["title"] == "Event à récupérer"


def test_get_event_returns_404_when_not_found():
    response = client.get(
        "/api/v1/events/00000000-0000-0000-0000-000000000000"
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_list_events():
    response = client.get("/api/v1/events")

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_list_upcoming_events():
    response = client.get("/api/v1/events/upcoming")

    assert response.status_code == 200

    events = response.json()

    assert isinstance(events, list)

    now = datetime.now(UTC)

    for event in events:
        event_date = datetime.fromisoformat(event["event_date"])
        assert event_date >= now - timedelta(seconds=5)


def test_update_event(authenticated_admin):
    create_response = client.post(
        "/api/v1/events",
        json={
            "title": "Event initial",
            "description": "Description initiale",
            "event_type": "CONCERT",
            "event_date": "2026-10-20T20:00:00Z",
        },
    )

    event_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/events/{event_id}",
        json={
            "title": "Event modifié",
            "city": "Paris",
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == event_id
    assert data["title"] == "Event modifié"
    assert data["city"] == "Paris"


def test_update_event_returns_404_when_not_found(authenticated_admin):
    response = client.patch(
        "/api/v1/events/00000000-0000-0000-0000-000000000000",
        json={"title": "Event modifié"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"


def test_delete_event(authenticated_admin):
    create_response = client.post(
        "/api/v1/events",
        json={
            "title": "Event à supprimer",
            "description": "Description",
            "event_type": "NEWS",
            "event_date": "2026-12-01T12:00:00Z",
        },
    )

    event_id = create_response.json()["id"]

    response = client.delete(f"/api/v1/events/{event_id}")

    assert response.status_code == 204
    assert response.content == b""

    get_response = client.get(f"/api/v1/events/{event_id}")

    assert get_response.status_code == 404

def test_artist_cannot_create_event():
    artist_user = User(
        email=f"artist-{uuid4()}@magnify.music",
        password_hash="hashed-password",
        role=UserRole.ARTIST,
        artist_id=uuid4(),
    )

    async def fake_authenticated_user() -> User:
        return artist_user

    app.dependency_overrides[get_authenticated_user] = fake_authenticated_user

    try:
        response = client.post(
            "/api/v1/events",
            json={
                "title": "Forbidden Event",
                "description": "Event that should not be created.",
                "event_type": "CONCERT",
                "event_date": "2026-10-15T20:00:00Z",
            },
        )

        assert response.status_code == 403
        assert response.json() == {
            "detail": "Accès administrateur requis."
        }
    finally:
        app.dependency_overrides.clear()


def test_artist_cannot_update_event():
    event = Event(
        title="Event To Update",
        description="Description",
        event_type=EventType.CONCERT,
        event_date=datetime(2026, 10, 20, 20, 0, tzinfo=UTC),
    )

    import asyncio

    async def save_event() -> None:
        async with AsyncSessionLocal() as session:
            repository = EventRepository(session)
            await repository.save(event)

    asyncio.run(save_event())

    artist_user = User(
        email=f"artist-{uuid4()}@magnify.music",
        password_hash="hashed-password",
        role=UserRole.ARTIST,
        artist_id=uuid4(),
    )

    async def fake_authenticated_user() -> User:
        return artist_user

    app.dependency_overrides[get_authenticated_user] = fake_authenticated_user

    try:
        response = client.patch(
            f"/api/v1/events/{event.id}",
            json={"title": "Forbidden Update"},
        )

        assert response.status_code == 403
        assert response.json() == {
            "detail": "Accès administrateur requis."
        }
    finally:
        app.dependency_overrides.clear()


def test_artist_cannot_delete_event():
    event = Event(
        title="Event To Delete",
        description="Description",
        event_type=EventType.CONCERT,
        event_date=datetime(2026, 12, 1, 12, 0, tzinfo=UTC),
    )

    import asyncio

    async def save_event() -> None:
        async with AsyncSessionLocal() as session:
            repository = EventRepository(session)
            await repository.save(event)

    asyncio.run(save_event())

    artist_user = User(
        email=f"artist-{uuid4()}@magnify.music",
        password_hash="hashed-password",
        role=UserRole.ARTIST,
        artist_id=uuid4(),
    )

    async def fake_authenticated_user() -> User:
        return artist_user

    app.dependency_overrides[get_authenticated_user] = fake_authenticated_user

    try:
        response = client.delete(
            f"/api/v1/events/{event.id}",
        )

        assert response.status_code == 403
        assert response.json() == {
            "detail": "Accès administrateur requis."
        }
    finally:
        app.dependency_overrides.clear()

def test_create_event_rejects_unknown_artist(authenticated_admin):
    response = client.post(
        "/api/v1/events",
        json={
            "title": "Unknown Artist Event",
            "description": "Test event",
            "event_type": "CONCERT",
            "event_date": "2026-10-01T20:00:00+00:00",
            "location": "Paris",
            "artist_id": str(uuid4()),
        },
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Artist not found"}

def test_update_event_rejects_unknown_artist(authenticated_admin):
    # créer un event sans artiste
    create_response = client.post(
        "/api/v1/events",
        json={
            "title": f"Event {uuid4()}",
            "description": "Test event",
            "event_type": "CONCERT",
            "event_date": "2026-10-01T20:00:00+00:00",
        },
    )

    assert create_response.status_code == 201
    event_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/events/{event_id}",
        json={
            "artist_id": str(uuid4()),
        },
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Artist not found"}

@pytest.mark.asyncio
async def test_update_event_can_change_artist(authenticated_admin):
    artist_id = uuid4()

    artist = Artist(
        id=artist_id,
        name=f"Test Artist {uuid4()}",
    )

    async with AsyncSessionLocal() as session:
        repository = ArtistRepository(session)
        await repository.save(artist)

    create_response = client.post(
        "/api/v1/events",
        json={
            "title": f"Event {uuid4()}",
            "description": "Test event",
            "event_type": "CONCERT",
            "event_date": "2026-10-01T20:00:00+00:00",
        },
    )

    assert create_response.status_code == 201
    event_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/events/{event_id}",
        json={
            "artist_id": str(artist_id),
        },
    )

    assert response.status_code == 200
    assert response.json()["artist_id"] == str(artist_id)

@pytest.mark.asyncio
async def test_update_event_without_artist_id_keeps_existing_artist(
    authenticated_admin,
):
    artist_id = uuid4()

    artist = Artist(
        id=artist_id,
        name=f"Test Artist {uuid4()}",
    )

    async with AsyncSessionLocal() as session:
        repository = ArtistRepository(session)
        await repository.save(artist)

    create_response = client.post(
        "/api/v1/events",
        json={
            "title": f"Event {uuid4()}",
            "description": "Test event",
            "event_type": "CONCERT",
            "event_date": "2026-10-01T20:00:00+00:00",
            "artist_id": str(artist_id),
        },
    )

    assert create_response.status_code == 201
    event_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/events/{event_id}",
        json={
            "title": "Updated Event",
        },
    )

    assert response.status_code == 200
    assert response.json()["artist_id"] == str(artist_id)

@pytest.mark.asyncio
async def test_update_event_can_clear_artist(
    authenticated_admin,
):
    artist_id = uuid4()

    artist = Artist(
        id=artist_id,
        name=f"Test Artist {uuid4()}",
    )

    async with AsyncSessionLocal() as session:
        repository = ArtistRepository(session)
        await repository.save(artist)

    create_response = client.post(
        "/api/v1/events",
        json={
            "title": f"Event {uuid4()}",
            "description": "Test event",
            "event_type": "CONCERT",
            "event_date": "2026-10-01T20:00:00+00:00",
            "artist_id": str(artist_id),
        },
    )

    assert create_response.status_code == 201
    event_id = create_response.json()["id"]

    response = client.patch(
        f"/api/v1/events/{event_id}",
        json={
            "artist_id": None,
        },
    )

    assert response.status_code == 200
    assert response.json()["artist_id"] is None

@pytest.mark.asyncio
async def test_delete_artist_returns_409_when_referenced_by_event(
    authenticated_admin,
):
    artist = Artist(
        id=uuid4(),
        name=f"Referenced Artist {uuid4()}",
    )

    async with AsyncSessionLocal() as session:
        artist_repository = ArtistRepository(session)
        await artist_repository.save(artist)

    create_response = client.post(
        "/api/v1/events",
        json={
            "title": f"Referenced Event {uuid4()}",
            "description": "Test event",
            "event_type": "CONCERT",
            "event_date": "2026-10-01T20:00:00+00:00",
            "artist_id": str(artist.id),
        },
    )

    assert create_response.status_code == 201

    response = client.delete(
        f"/api/v1/artists/{artist.id}",
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": (
            "Impossible de supprimer un artiste associé "
            "à des données existantes."
        )
    }