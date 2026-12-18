
from contextlib import asynccontextmanager

from fastapi import FastAPI

from backend.api.routes import (
    auth,
    chat,
    documents,
    evaluation,
    monitoring,
)
from backend.core.config import settings
from backend.core.observability import log_event


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage application startup and shutdown."""

    log_event(
        "Application startup",
        app_name=settings.app_name,
        environment=settings.app_env,
    )

    yield

    log_event("Application shutdown")


app = FastAPI(
    title=settings.app_name,
    description=(
        "Enterprise GenAI Knowledge Assistant "
        "with document ingestion, RAG, access control, "
        "evaluation and system monitoring."
    ),
    version="1.0.0",
    debug=settings.debug,
    lifespan=lifespan,
)


# Register API routers
app.include_router(auth.router)
app.include_router(chat.router)
app.include_router(documents.router)
app.include_router(evaluation.router)
app.include_router(monitoring.router)


@app.get("/", tags=["Application"])
def root():
    """Return basic application information."""

    return {
        "application": settings.app_name,
        "status": "running",
        "version": "1.0.0",
        "documentation": "/docs",
    }
