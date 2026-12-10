from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from magnify_api.infrastructure.config import (
    check_production_settings,
    get_cors_allowed_origins,
)
from magnify_api.interfaces.routers.artists import router as artists_router
from magnify_api.interfaces.routers.auth import router as auth_router
from magnify_api.interfaces.routers.contact import admin_router as admin_contact_router
from magnify_api.interfaces.routers.contact import router as contact_router
from magnify_api.interfaces.routers.events import admin_router as admin_events_router
from magnify_api.interfaces.routers.events import router as events_router
from magnify_api.interfaces.routers.health import router as health_router
from magnify_api.interfaces.routers.me import router as me_router
from magnify_api.interfaces.routers.news import admin_router as admin_news_router
from magnify_api.interfaces.routers.news import router as news_router
from magnify_api.interfaces.routers.releases import (
    admin_router as admin_releases_router,
)
from magnify_api.interfaces.routers.releases import router as releases_router
from magnify_api.interfaces.routers.users import router as users_router

check_production_settings()

app = FastAPI(title="Magnify Music API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_allowed_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router)
app.include_router(artists_router)
app.include_router(releases_router)
app.include_router(events_router)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(me_router)
app.include_router(news_router)
app.include_router(admin_news_router)
app.include_router(admin_releases_router)
app.include_router(admin_events_router)
app.include_router(contact_router)
app.include_router(admin_contact_router)
