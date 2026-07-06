from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api.routes import analysis, auth, db_connector, games, import_routes, platform_auth
from app.api.routes import profile as profile_routes
from app.api.routes import sparring as sparring_routes
from app.api.routes import coaching as coaching_routes
from app.api.ws import engine as ws_engine
from app.api.ws import game as ws_game
from app.config import get_settings
from app.core.chroma_store import init_chroma
from app.core.database import close_db, init_db
from app.core.logging_config import configure_logging
from app.core.neo4j_graph import close_neo4j, init_neo4j
from app.core.rate_limit import limiter
from app.core.redis_cache import close_redis, init_redis
from app.pipeline.async_writer import start_drain_loop, stop_drain_loop
from app.tasks.celery_app import celery_app  # noqa: F401 — ensure Celery app is loaded

configure_logging()


async def _noop_write_handler(payload: dict) -> None:
    """Default no-op write handler; replace with DB writer in production."""
    pass


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan: initialise all connections and background tasks."""
    await init_redis()
    await init_neo4j()
    init_chroma()
    init_db()
    drain_task = await start_drain_loop(_noop_write_handler)
    yield
    await stop_drain_loop()
    await close_redis()
    await close_neo4j()
    await close_db()


def create_app() -> FastAPI:
    """Create and configure the FastAPI application."""
    settings = get_settings()
    app = FastAPI(title="CaissaMinds", version="1.0.0", lifespan=lifespan)

    # Rate limiter
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.allowed_origins_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(auth.router, prefix="/api/v1")
    app.include_router(games.router, prefix="/api/v1")
    app.include_router(analysis.router, prefix="/api/v1")
    app.include_router(platform_auth.router, prefix="/api/v1")
    app.include_router(import_routes.router, prefix="/api/v1")
    app.include_router(db_connector.router, prefix="/api/v1")
    app.include_router(profile_routes.router, prefix="/api/v1")
    app.include_router(coaching_routes.router, prefix="/api/v1")
    app.include_router(sparring_routes.router, prefix="/api/v1")
    app.include_router(ws_game.router, prefix="/ws")
    app.include_router(ws_engine.router, prefix="/ws")

    @app.get("/health")
    async def health():
        return {"status": "ok"}

    return app


app = create_app()
