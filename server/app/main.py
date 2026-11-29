from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import Engine, text
from sqlalchemy.exc import SQLAlchemyError
from starlette.concurrency import run_in_threadpool

from app.core.config import get_settings
from app.core.exception_handlers import register_exception_handlers
from app.db.session import engine
from app.routers.health import router as health_router
from app.routers.todos import router as todos_router


def verify_database_connection(database_engine: Engine) -> None:
    """Execute the startup database connectivity check."""
    with database_engine.connect() as connection:
        connection.execute(text("SELECT 1")).scalar_one()


@asynccontextmanager
async def lifespan(application: FastAPI) -> AsyncIterator[None]:
    """Verify database access at startup and release the engine at shutdown."""
    database_engine = getattr(application.state, "database_engine", engine)
    try:
        try:
            await run_in_threadpool(verify_database_connection, database_engine)
        except SQLAlchemyError:
            raise RuntimeError(
                "Database connectivity check failed during application startup."
            ) from None
        yield
    finally:
        await run_in_threadpool(database_engine.dispose)


def create_app() -> FastAPI:
    settings = get_settings()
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


app = create_app()
