from datetime import date

from magnify_api.infrastructure.database.connection import AsyncSessionLocal
from magnify_api.infrastructure.database.repositories.moment_repository import (
    MomentRepository,
)
from magnify_api.infrastructure.database.repositories.site_page_repository import (
    SitePageRepository,
)
from magnify_core.domain.models import Moment, SitePage

URL = "https://www.youtube.com/watch?v=dQw4w9WgXcQ"


async def test_save_get_update_and_delete_moment():
    moment = Moment(guest_name="Jane", youtube_url=URL, recorded_on=date(2026, 1, 2))

    async with AsyncSessionLocal() as session:
        await MomentRepository(session).save(moment)

    async with AsyncSessionLocal() as session:
        repository = MomentRepository(session)
        found = await repository.get_by_id(moment.id)
        assert found is not None
        assert found.guest_name == "Jane"
        assert found.recorded_on == date(2026, 1, 2)

        found.update_details(title="Live", clear={"recorded_on"})
        found.publish()
        await repository.save(found)

    async with AsyncSessionLocal() as session:
        repository = MomentRepository(session)
        found = await repository.get_by_id(moment.id)
        assert found.title == "Live"
        assert found.recorded_on is None
        assert found.is_published is True
        assert moment.id in [m.id for m in await repository.list_published()]
        assert await repository.delete(moment.id) is True
        assert await repository.delete(moment.id) is False


async def test_published_moments_are_sorted_by_recording_date():
    old = Moment(guest_name="Ancien", youtube_url=URL, recorded_on=date(1990, 1, 1))
    new = Moment(guest_name="Récent", youtube_url=URL, recorded_on=date(2099, 1, 1))
    for moment in (old, new):
        moment.publish()

    async with AsyncSessionLocal() as session:
        repository = MomentRepository(session)
        await repository.save(old)
        await repository.save(new)
        ids = [m.id for m in await repository.list_published()]

    assert ids.index(new.id) < ids.index(old.id)


async def test_site_page_upsert():
    async with AsyncSessionLocal() as session:
        repository = SitePageRepository(session)
        await repository.save(SitePage(slug="test-repo-page", title="T", body="A"))
        page = await repository.get_by_slug("test-repo-page")
        page.update(title="T2", body="B")
        await repository.save(page)

    async with AsyncSessionLocal() as session:
        page = await SitePageRepository(session).get_by_slug("test-repo-page")

    assert page.title == "T2"
    assert page.body == "B"
