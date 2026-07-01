"""Application factory and ASGI entrypoint."""

from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from approval_service.api.v1 import approval_requests, health
from approval_service.schemas.common import ErrorResponse
from approval_service.services.errors import (
    ConflictError,
    NotFoundError,
    ValidationError,
)


def _error_response(status_code: int, message: str) -> JSONResponse:
    """Build a JSON error envelope (generic message, no sensitive data)."""
    body = ErrorResponse(error=message).model_dump(by_alias=True)
    return JSONResponse(status_code=status_code, content=body)


def _register_error_handlers(app: FastAPI) -> None:
    """Map domain errors to HTTP responses."""

    async def not_found_handler(_: Request, exc: NotFoundError) -> JSONResponse:
        return _error_response(status.HTTP_404_NOT_FOUND, str(exc))

    async def conflict_handler(_: Request, exc: ConflictError) -> JSONResponse:
        return _error_response(status.HTTP_409_CONFLICT, str(exc))

    async def validation_handler(_: Request, exc: ValidationError) -> JSONResponse:
        return _error_response(status.HTTP_422_UNPROCESSABLE_ENTITY, str(exc))

    app.add_exception_handler(NotFoundError, not_found_handler)  # type: ignore[arg-type]
    app.add_exception_handler(ConflictError, conflict_handler)  # type: ignore[arg-type]
    app.add_exception_handler(ValidationError, validation_handler)  # type: ignore[arg-type]


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    app = FastAPI(title="approval-service", version="0.1.0")
    app.include_router(health.router)
    app.include_router(approval_requests.router)
    _register_error_handlers(app)
    return app


app = create_app()
