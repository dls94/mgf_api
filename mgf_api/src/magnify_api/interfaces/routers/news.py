from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Response, status

from magnify_api.infrastructure.database.dependencies import (
    get_create_news_use_case,
    get_delete_news_use_case,
    get_list_news_use_case,
    get_news_use_case,
    get_publish_news_use_case,
    get_unpublish_news_use_case,
    get_update_news_use_case,
)
from magnify_api.infrastructure.security.admin_access import require_admin
from magnify_api.interfaces.schemas.news import NewsCreate, NewsResponse, NewsUpdate
from magnify_core.application.use_cases.news import (
    CreateNews,
    DeleteNews,
    GetNews,
    ListNews,
    PublishNews,
    UnpublishNews,
    UpdateNews,
)
from magnify_core.domain.models import News

NEWS_NOT_FOUND = "Actualité introuvable."

# Vitrine : uniquement les actualités publiées.
router = APIRouter(prefix="/api/v1/news", tags=["news"])

# Back-office : toutes les actualités, réservé aux administrateurs.
admin_router = APIRouter(
    prefix="/api/v1/admin/news",
    tags=["admin: news"],
    dependencies=[Depends(require_admin)],
)


@router.get("", response_model=list[NewsResponse])
async def list_published_news(
    use_case: ListNews = Depends(get_list_news_use_case),
) -> list[News]:
    return await use_case.execute_published()


@router.get("/{news_id}", response_model=NewsResponse)
async def get_published_news(
    news_id: UUID,
    use_case: GetNews = Depends(get_news_use_case),
) -> News:
    news = await use_case.execute(news_id)

    if news is None or not news.is_published:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NEWS_NOT_FOUND)

    return news


@admin_router.get("", response_model=list[NewsResponse])
async def list_all_news(
    use_case: ListNews = Depends(get_list_news_use_case),
) -> list[News]:
    return await use_case.execute()


@admin_router.post("", response_model=NewsResponse, status_code=status.HTTP_201_CREATED)
async def create_news(
    data: NewsCreate,
    use_case: CreateNews = Depends(get_create_news_use_case),
) -> News:
    try:
        return await use_case.execute(
            title=data.title,
            content=data.content,
            cover_image_url=data.cover_image_url,
            link_url=data.link_url,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@admin_router.get("/{news_id}", response_model=NewsResponse)
async def get_news(
    news_id: UUID,
    use_case: GetNews = Depends(get_news_use_case),
) -> News:
    return _found(await use_case.execute(news_id))


@admin_router.patch("/{news_id}", response_model=NewsResponse)
async def update_news(
    news_id: UUID,
    data: NewsUpdate,
    use_case: UpdateNews = Depends(get_update_news_use_case),
) -> News:
    try:
        news = await use_case.execute(
            news_id=news_id,
            title=data.title,
            content=data.content,
            cover_image_url=data.cover_image_url,
            cover_image_url_provided="cover_image_url" in data.model_fields_set,
            link_url=data.link_url,
            link_url_provided="link_url" in data.model_fields_set,
        )
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return _found(news)


@admin_router.post("/{news_id}/publish", response_model=NewsResponse)
async def publish_news(
    news_id: UUID,
    use_case: PublishNews = Depends(get_publish_news_use_case),
) -> News:
    try:
        return _found(await use_case.execute(news_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@admin_router.post("/{news_id}/unpublish", response_model=NewsResponse)
async def unpublish_news(
    news_id: UUID,
    use_case: UnpublishNews = Depends(get_unpublish_news_use_case),
) -> News:
    try:
        return _found(await use_case.execute(news_id))
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@admin_router.delete("/{news_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_news(
    news_id: UUID,
    use_case: DeleteNews = Depends(get_delete_news_use_case),
) -> Response:
    if not await use_case.execute(news_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NEWS_NOT_FOUND)

    return Response(status_code=status.HTTP_204_NO_CONTENT)


def _found(news: News | None) -> News:
    if news is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=NEWS_NOT_FOUND)

    return news
