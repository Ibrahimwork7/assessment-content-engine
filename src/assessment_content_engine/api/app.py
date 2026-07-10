"""FastAPI application.

``create_app`` builds the application: lifespan wiring for settings/logging,
exception handlers mapping the core error hierarchy to HTTP responses, the
``GET /health`` endpoint, and the dataset / statistics / generation routes.
"""

from __future__ import annotations

import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from assessment_content_engine import __version__
from assessment_content_engine.api.routes import router
from assessment_content_engine.core import (
    ConfigurationError,
    DataValidationError,
    EngineError,
    IntegrityError,
    StorageError,
    configure_logging,
    get_settings,
)

logger = logging.getLogger(__name__)

_ERROR_STATUS_CODES: dict[type[Exception], int] = {
    ConfigurationError: 500,
    DataValidationError: 422,
    IntegrityError: 500,
    StorageError: 500,
}

# Client-facing messages only; internal details stay in the server log.
_ERROR_MESSAGES = {
    422: "The submitted data failed validation.",
    500: "Internal server error.",
}


@asynccontextmanager
async def _lifespan(app: FastAPI) -> AsyncIterator[None]:
    settings = get_settings()
    configure_logging(settings)
    logger.info("Assessment Content Engine started (environment=%s)", settings.environment)
    yield
    logger.info("Assessment Content Engine shutting down")


async def _handle_engine_error(request: Request, exc: Exception) -> JSONResponse:
    """Map EngineError subclasses to HTTP responses without leaking internals."""
    status_code = _ERROR_STATUS_CODES.get(type(exc), 500)
    logger.error(
        "%s during %s %s: %s", type(exc).__name__, request.method, request.url.path, exc
    )
    return JSONResponse(status_code=status_code, content={"detail": _ERROR_MESSAGES[status_code]})


def create_app() -> FastAPI:
    """Build and return the FastAPI application."""
    settings = get_settings()
    app = FastAPI(
        title="Assessment Content Engine",
        version=__version__,
        lifespan=_lifespan,
    )
    app.add_exception_handler(EngineError, _handle_engine_error)

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {
            "status": "ok",
            "version": __version__,
            "environment": settings.environment,
        }

    app.include_router(router)
    return app
