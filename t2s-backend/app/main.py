from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.trustedhost import TrustedHostMiddleware

import logging

from app.api.v1.router import api_router
from app.core.config import Settings, get_settings
from app.core.exceptions import register_exception_handlers
from app.core.lifespan import lifespan
from app.core.logging import setup_logging
from app.middleware.access_log import AccessLogMiddleware
from app.middleware.request_id import RequestIDMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.schemas.common import ErrorResponse
from app.services.email_service import DevelopmentEmailService, SMTPEmailService

logger = logging.getLogger(__name__)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    setup_logging(settings.log_level)

    app = FastAPI(
        title=settings.app_name,
        version="0.1.0",
        lifespan=lifespan,
        docs_url=None if settings.is_production else "/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else f"{settings.api_v1_prefix}/openapi.json",
        responses={422: {"model": ErrorResponse}},
    )
    app.state.settings = settings
    smtp_email_sender = SMTPEmailService(settings)
    if settings.app_env.lower() == "development" and not smtp_email_sender.is_configured:
        app.state.email_sender = DevelopmentEmailService(settings)
        logger.info(
            "Email delivery: using local development console outbox (frontend=%s)",
            settings.frontend_base_url,
        )
    else:
        app.state.email_sender = smtp_email_sender
        logger.info(
            "Email delivery: using SMTP sender (host=%s, port=%s, frontend=%s, configured=%s)",
            settings.smtp_host,
            settings.smtp_port,
            settings.frontend_base_url,
            smtp_email_sender.is_configured,
        )
    app.state.redis_client = None
    register_exception_handlers(app)

    # add_middleware inserts at the front, making the last middleware outermost.
    # Keep CORS outside host/security/request middleware so even their error
    # responses carry the configured allow-origin and credentials headers.
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_hosts)
    app.add_middleware(SecurityHeadersMiddleware)
    app.add_middleware(AccessLogMiddleware)
    app.add_middleware(RequestIDMiddleware)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_allowed_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "X-Request-ID"],
        expose_headers=["X-Request-ID", "Retry-After"],
    )

    app.include_router(api_router, prefix=settings.api_v1_prefix)
    return app


app = create_app()
