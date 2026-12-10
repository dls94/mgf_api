from uuid import uuid4

from fastapi.testclient import TestClient

from magnify_api.main import app

client = TestClient(app)


def test_unknown_page_is_404():
    response = client.get(f"/api/v1/pages/page-{uuid4().hex}")

    assert response.status_code == 404
    assert response.json()["detail"] == "Page introuvable."


def test_admin_saves_page_and_public_reads_it(authenticated_admin):
    slug = f"page-{uuid4().hex}"

    response = client.put(
        f"/api/v1/admin/pages/{slug}",
        json={"title": "Magnify Moments", "body": "Présentation"},
    )
    assert response.status_code == 200
    assert response.json()["body"] == "Présentation"

    response = client.put(
        f"/api/v1/admin/pages/{slug}",
        json={"title": "Magnify Moments", "body": "Nouveau texte"},
    )
    assert response.status_code == 200

    public = client.get(f"/api/v1/pages/{slug}")
    assert public.status_code == 200
    assert public.json()["title"] == "Magnify Moments"
    assert public.json()["body"] == "Nouveau texte"
    assert "updated_at" in public.json()


def test_save_page_validates(authenticated_admin):
    response = client.put(
        "/api/v1/admin/pages/magnify-moments", json={"title": " ", "body": ""}
    )
    assert response.status_code == 400

    response = client.put(
        "/api/v1/admin/pages/Pas_Valide", json={"title": "T", "body": ""}
    )
    assert response.status_code == 400


def test_save_page_requires_admin(authenticated_artist):
    response = client.put(
        "/api/v1/admin/pages/magnify-moments", json={"title": "T", "body": ""}
    )

    assert response.status_code == 403
