"""Startup / shutdown hooks. The DB engine is created here and disposed on shutdown."""
import logging
import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from redis import Redis

from app.db.session import create_db_engine, create_session_factory

logger = logging.getLogger(__name__)


async def _student_reminder_worker(session_factory) -> None:
    from app.services.student_reminder_service import deliver_due_student_reminders

    while True:
        try:
            def deliver() -> int:
                with session_factory() as db:
                    return deliver_due_student_reminders(db)

            delivered = await asyncio.to_thread(deliver)
            if delivered:
                logger.info("Delivered due student reminders", extra={"count": delivered})
        except Exception:
            # The database may not be migrated yet during development startup;
            # keep the worker alive and retry on the next polling interval.
            logger.exception("Student reminder delivery pass failed")
        await asyncio.sleep(30)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("Application starting")
    settings = app.state.settings
    engine = None
    managed_redis = None
    app.state.engine = None
    app.state.session_factory = None
    reminder_worker = None
    if settings.database_url is not None:
        engine = create_db_engine(settings)  # lazy: does not connect yet
        app.state.engine = engine
        app.state.session_factory = create_session_factory(engine)
        reminder_worker = asyncio.create_task(_student_reminder_worker(app.state.session_factory))
    else:
        logger.warning("DATABASE_URL not configured; database features are unavailable")
    if app.state.redis_client is None and settings.redis_url is not None:
        managed_redis = Redis.from_url(
            settings.redis_url.get_secret_value(),
            decode_responses=True,
            socket_connect_timeout=1,
            socket_timeout=1,
        )
        app.state.redis_client = managed_redis
    elif app.state.redis_client is None and settings.app_env.lower() == "development":
        # Keep the same auth rate-limit and token-revocation interfaces available
        # on a single-machine development server without requiring Redis.
        from app.security.development_store import DevelopmentAuthStore

        app.state.redis_client = DevelopmentAuthStore()
    try:
        yield
    finally:
        if reminder_worker is not None:
            reminder_worker.cancel()
            try:
                await reminder_worker
            except asyncio.CancelledError:
                pass
        if engine is not None:
            engine.dispose()
        if managed_redis is not None:
            managed_redis.close()
            app.state.redis_client = None
        elif settings.app_env.lower() == "development":
            app.state.redis_client = None
        logger.info("Application shutting down")
