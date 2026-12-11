from uuid import uuid4

from fastapi.testclient import TestClient

from magnify_api.main import app

client = TestClient(app)

NEWS_PAYLOAD = {
    "title": "Nouvelle signature",
    "content": "Le label accueille un nouvel artiste.",
    "cover_image_url": "https://example.com/news.jpg",
}


def _create_news(**overrides) -> dict:
    response = client.post("/api/v1/admin/news", json={**NEWS_PAYLOAD, **overrides})
    assert response.status_code == 201
    return response.json()


def test_admin_creates_news_as_draft(authenticated_admin):
    data = _create_news()

    assert data["title"] == "Nouvelle signature"
    assert data["content"] == "Le label accueille un nouvel artiste."
    assert data["cover_image_url"] == "https://example.com/news.jpg"
    assert data["is_published"] is False
    assert data["published_at"] is None
    assert "id" in data and "created_at" in data


def test_create_news_rejects_blank_title(authenticated_admin):
    response = client.post(
        "/api/v1/admin/news", json={**NEWS_PAYLOAD, "title": "   "}
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Le titre de l'actualité est obligatoire."


def test_draft_is_hidden_from_public_until_published(authenticated_admin):
    news = _create_news(title=f"Actu {uuid4()}")

    public_ids = [item["id"] for item in client.get("/api/v1/news").json()]
    assert news["id"] not in public_ids
    assert client.get(f"/api/v1/news/{news['id']}").status_code == 404

    response = client.post(f"/api/v1/admin/news/{news['id']}/publish")
    assert response.status_code == 200
    assert response.json()["is_published"] is True
    assert response.json()["published_at"] is not None

    public = client.get("/api/v1/news")
    assert public.status_code == 200
    assert news["id"] in [item["id"] for item in public.json()]
    assert client.get(f"/api/v1/news/{news['id']}").status_code == 200


def test_unpublish_hides_news_again(authenticated_admin):
    news = _create_news()
    client.post(f"/api/v1/admin/news/{news['id']}/publish")

    response = client.post(f"/api/v1/admin/news/{news['id']}/unpublish")

    assert response.status_code == 200
    assert response.json()["is_published"] is False
    assert client.get(f"/api/v1/news/{news['id']}").status_code == 404


def test_publish_twice_returns_409(authenticated_admin):
    news = _create_news()
    client.post(f"/api/v1/admin/news/{news['id']}/publish")

    response = client.post(f"/api/v1/admin/news/{news['id']}/publish")

    assert response.status_code == 409
    assert response.json()["detail"] == "L'actualité est déjà publiée."


def test_admin_lists_drafts_and_gets_one(authenticated_admin):
    news = _create_news()

    listing = client.get("/api/v1/admin/news")
    assert listing.status_code == 200
    assert news["id"] in [item["id"] for item in listing.json()]

    detail = client.get(f"/api/v1/admin/news/{news['id']}")
    assert detail.status_code == 200
    assert detail.json()["title"] == "Nouvelle signature"


def test_admin_updates_news(authenticated_admin):
    news = _create_news()

    response = client.patch(
        f"/api/v1/admin/news/{news['id']}",
        json={"title": "Titre modifié", "cover_image_url": None},
    )

    assert response.status_code == 200
    data = response.json()
    assert data["title"] == "Titre modifié"
    assert data["content"] == NEWS_PAYLOAD["content"]
    assert data["cover_image_url"] is None


def test_admin_deletes_news(authenticated_admin):
    news = _create_news()

    assert client.delete(f"/api/v1/admin/news/{news['id']}").status_code == 204
    assert client.get(f"/api/v1/admin/news/{news['id']}").status_code == 404


def test_unknown_news_returns_404(authenticated_admin):
    unknown = uuid4()

    assert client.get(f"/api/v1/admin/news/{unknown}").status_code == 404
    assert client.patch(
        f"/api/v1/admin/news/{unknown}", json={"title": "x"}
    ).status_code == 404
    assert client.post(f"/api/v1/admin/news/{unknown}/publish").status_code == 404
    assert client.delete(f"/api/v1/admin/news/{unknown}").status_code == 404


def test_admin_news_routes_require_authentication():
    assert client.get("/api/v1/admin/news").status_code == 401
    assert client.post("/api/v1/admin/news", json=NEWS_PAYLOAD).status_code == 401


def test_artist_cannot_manage_news(authenticated_artist):
    assert client.get("/api/v1/admin/news").status_code == 403
    assert client.post("/api/v1/admin/news", json=NEWS_PAYLOAD).status_code == 403


def test_news_link_is_saved_shown_publicly_and_can_be_cleared(authenticated_admin):
    news = _create_news(link_url="https://www.youtube.com/@magnifymusic")
    assert news["link_url"] == "https://www.youtube.com/@magnifymusic"

    client.post(f"/api/v1/admin/news/{news['id']}/publish")
    public = client.get(f"/api/v1/news/{news['id']}")
    assert public.json()["link_url"] == "https://www.youtube.com/@magnifymusic"

    kept = client.patch(f"/api/v1/admin/news/{news['id']}", json={"title": "Autre"})
    assert kept.json()["link_url"] == "https://www.youtube.com/@magnifymusic"

    cleared = client.patch(f"/api/v1/admin/news/{news['id']}", json={"link_url": None})
    assert cleared.json()["link_url"] is None
