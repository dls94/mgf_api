from datetime import UTC, datetime, timedelta

from magnify_api.infrastructure.database.connection import AsyncSessionLocal
from magnify_api.infrastructure.database.repositories.news_repository import (
    NewsRepository,
)
from magnify_core.domain.models import News


async def test_save_and_get_news():
    news = News(
        title="Nouvelle signature",
        content="Bienvenue à notre nouvel artiste.",
        cover_image_url="https://example.com/news.jpg",
    )

    async with AsyncSessionLocal() as session:
        await NewsRepository(session).save(news)

    async with AsyncSessionLocal() as session:
        found = await NewsRepository(session).get_by_id(news.id)

    assert found is not None
    assert found.title == "Nouvelle signature"
    assert found.content == "Bienvenue à notre nouvel artiste."
    assert found.cover_image_url == "https://example.com/news.jpg"
    assert found.is_published is False
    assert found.published_at is None


async def test_save_updates_existing_news():
    news = News(title="Titre", content="Contenu")

    async with AsyncSessionLocal() as session:
        repository = NewsRepository(session)
        await repository.save(news)
        news.update_content(title="Titre modifié")
        news.publish()
        await repository.save(news)

    async with AsyncSessionLocal() as session:
        found = await NewsRepository(session).get_by_id(news.id)

    assert found.title == "Titre modifié"
    assert found.is_published is True
    assert found.published_at is not None


async def test_list_published_hides_drafts_most_recent_first():
    draft = News(title="Brouillon", content="...")
    older = News(title="Ancienne", content="...")
    older.publish()
    older.published_at = datetime.now(UTC) - timedelta(days=30)
    newer = News(title="Récente", content="...")
    newer.publish()

    async with AsyncSessionLocal() as session:
        repository = NewsRepository(session)
        for news in (draft, older, newer):
            await repository.save(news)
        published = await repository.list_published()
        everything = await repository.list_all()

    published_ids = [news.id for news in published]
    assert draft.id not in published_ids
    assert published_ids.index(newer.id) < published_ids.index(older.id)
    assert {draft.id, older.id, newer.id} <= {news.id for news in everything}


async def test_delete_news():
    news = News(title="À supprimer", content="...")

    async with AsyncSessionLocal() as session:
        repository = NewsRepository(session)
        await repository.save(news)

        assert await repository.delete(news.id) is True
        assert await repository.delete(news.id) is False
        assert await repository.get_by_id(news.id) is None
