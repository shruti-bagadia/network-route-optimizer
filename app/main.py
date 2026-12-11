"""FastAPI application factory.

Run with:  uvicorn app.main:app --reload
"""

import os
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app import models  # noqa: F401  (registers tables on Base.metadata)
from app.db import Base, make_engine, make_session_factory
from app.errors import register_error_handlers
from app.routers import edges, nodes, routes

DEFAULT_DATABASE_URL = "sqlite:///./network.db"


def create_app(database_url: str | None = None) -> FastAPI:
    engine = make_engine(database_url or os.getenv("DATABASE_URL", DEFAULT_DATABASE_URL))

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        Base.metadata.create_all(engine)
        yield
        engine.dispose()

    app = FastAPI(title="Network Route Optimizer", version="0.1.0", lifespan=lifespan)
    app.state.session_factory = make_session_factory(engine)

    register_error_handlers(app)
    app.include_router(nodes.router)
    app.include_router(edges.router)
    app.include_router(routes.router)
    return app


app = create_app()
