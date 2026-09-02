"""
CaissaMinds FastAPI application entry point.

TECHNICAL: Instantiates FastAPI, configures CORS from environment, registers
auth router, and runs PostgreSQL/MongoDB initialisation on startup.

PLAIN ENGLISH: Starts the backend server and wires up login routes and
database connections.

Phase: 3 | Sprint: 9 | Author: Cursor
"""

from __future__ import annotations

import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.database import init_mongo_indexes, init_postgres
from backend.routers import auth

load_dotenv()

PREMIUM_MODE = os.getenv("PREMIUM_MODE", "false").lower() == "true"
CORS_ORIGINS = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")


def create_app() -> FastAPI:
    """
    TECHNICAL: Builds FastAPI instance with middleware, routers, and lifecycle hooks.

    PLAIN ENGLISH: Creates the backend app object used by Uvicorn and tests.

    Returns:
        Configured FastAPI application.

    Phase: 3 | Sprint: 9 | Author: Cursor
    """
    application = FastAPI(
        title="CaissaMinds API",
        version="0.1.0",
        description="Personalised AI chess coaching backend",
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=[origin.strip() for origin in CORS_ORIGINS if origin.strip()],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(auth.router)

    @application.on_event("startup")
    def on_startup() -> None:
        """
        TECHNICAL: Creates PostgreSQL tables and MongoDB indexes at boot.

        PLAIN ENGLISH: Prepares databases before serving requests.

        Phase: 3 | Sprint: 9 | Author: Cursor
        """
        if os.getenv("SKIP_DB_STARTUP", "false").lower() == "true":
            return
        init_postgres()
        if os.getenv("SKIP_MONGO_STARTUP", "false").lower() != "true":
            init_mongo_indexes()

    @application.get("/health")
    def health_check() -> dict[str, str | bool]:
        """
        TECHNICAL: Lightweight liveness endpoint for container health checks.

        PLAIN ENGLISH: Tells monitoring tools that the API is running.

        Returns:
            Service status payload.

        Phase: 3 | Sprint: 9 | Author: Cursor
        """
        return {"status": "ok", "premium_mode": PREMIUM_MODE}

    return application


app = create_app()
