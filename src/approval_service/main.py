"""Application factory and ASGI entrypoint."""

from fastapi import FastAPI

from approval_service.api.v1 import health


def create_app() -> FastAPI:
    """Build and configure the FastAPI application."""
    app = FastAPI(title="approval-service", version="0.1.0")
    app.include_router(health.router)
    return app


app = create_app()
