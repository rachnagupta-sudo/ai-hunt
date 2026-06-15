from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.core.logging import configure_logging, get_logger
from app.core.security_headers import SecurityHeadersMiddleware
from app.routers import (
    account,
    bookmarks,
    compare,
    health,
    me,
    news,
    profiles,
    recommendations,
    reviews,
    taxonomy,
    tools,
    webhooks,
)


def create_app() -> FastAPI:
    configure_logging()
    settings = get_settings()
    log = get_logger("app.main")

    app = FastAPI(
        title="AI Editorial API",
        version="0.1.0",
        docs_url="/docs",
        redoc_url=None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allow_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    # SecurityHeadersMiddleware runs on every response (NFR-6).
    app.add_middleware(SecurityHeadersMiddleware, settings=settings)

    app.include_router(account.router)
    app.include_router(bookmarks.router)
    app.include_router(compare.router)
    app.include_router(health.router)
    app.include_router(me.router)
    app.include_router(news.router)
    app.include_router(profiles.router)
    app.include_router(recommendations.router)
    app.include_router(reviews.router)
    app.include_router(taxonomy.router)
    app.include_router(tools.router)
    app.include_router(webhooks.router)

    log.info("app.startup", env=settings.env)
    return app


app = create_app()
