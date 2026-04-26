"""FastAPI entry point."""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from .cache import Cache
from .config import get_settings
from .routes import auth as auth_routes
from .routes import data as data_routes
from .routes import diagnostics as diag_routes
from .routes import push as push_routes

logging.basicConfig(level=logging.INFO)


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(title="BECO Deal Sourcing Quarterly Report")

    app.add_middleware(
        SessionMiddleware,
        secret_key=settings.session_secret,
        same_site="lax",
        https_only=False,  # Fly handles TLS termination; cookies travel internally over HTTP
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[settings.frontend_origin],
        allow_credentials=True,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )

    app.state.cache = Cache(settings.redis_url)

    app.include_router(auth_routes.router)
    app.include_router(data_routes.router)
    app.include_router(push_routes.router)
    app.include_router(diag_routes.router)

    @app.get("/health")
    async def health() -> dict:
        return {"ok": True, "cache": app.state.cache.kind}

    return app


app = create_app()
