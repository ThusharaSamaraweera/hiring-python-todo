from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool
from starlette.types import ASGIApp

from app.core.config import get_settings
from app.core.exception_handlers import register_exception_handlers
from app.core.logging import configure_logging
from app.db.session import engine
from app.middleware.request_logging import RequestLoggingMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.routers.health import router as health_router
from app.routers.todos import router as todos_router

logger = structlog.get_logger(__name__)


def verify_database_connection(database_engine: Engine) -> None:
    """Execute the startup database connectivity check."""
    with database_engine.connect() as connection:
        connection.execute(text("SELECT 1")).scalar_one()


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Verify database access at startup and release the engine at shutdown."""
    database_engine = getattr(application.state, "database_engine", engine)
    started = False
    logger.info("application_starting")
    try:
        try:
            await run_in_threadpool(verify_database_connection, database_engine)
        except SQLAlchemyError as exception:
            logger.error(
                "database_connection_failed",
                exception_type=type(exception).__name__,
            )
            raise RuntimeError(
                "Database connectivity check failed during application startup."
            ) from None
        logger.info("database_connection_verified")
        logger.info("application_started")
        started = True
        yield
    finally:
        await run_in_threadpool(database_engine.dispose)
        if started:
            logger.info("application_stopped")


def create_app() -> FastAPI:
    """Create and configure the FastAPI application instance."""
    settings = get_settings()
    configure_logging(log_level=settings.log_level, app_env=settings.app_env)
    application = FastAPI(
        title=settings.app_name,
        description=settings.app_description,
        version=settings.app_version,
        lifespan=lifespan,
    )
    register_exception_handlers(application)
    application.include_router(health_router)
    application.include_router(todos_router)
    return application


def compose_application(application: FastAPI) -> ASGIApp:
    """Wrap a configured FastAPI instance with the approved ASGI middleware."""
    settings = get_settings()
    cors_application = CORSMiddleware(
        application,
        allow_origins=settings.cors_allowed_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Content-Type", "X-Request-ID"],
        expose_headers=["X-Request-ID"],
        allow_credentials=False,
        max_age=600,
    )
    security_application = SecurityHeadersMiddleware(cors_application)
    return RequestLoggingMiddleware(security_application)


app = compose_application(create_app())
