
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from backend.api.dependencies import require_roles
from backend.core.config import settings
from backend.core.observability import LOG_FILE, logger
from backend.vector_store.chroma_store import get_collection_count

router = APIRouter(
    prefix="/monitoring",
    tags=["System Monitoring"],
)


@router.get("/health")
def health_check():
    """Return basic application health."""

    return {
        "status": "healthy",
        "application": settings.app_name,
        "environment": settings.app_env,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.get("/health/vector-db")
def vector_database_health():
    """Check whether the ChromaDB collection is accessible."""

    try:
        chunk_count = get_collection_count()

        return {
            "status": "healthy",
            "database": "ChromaDB",
            "collection": "enterprise_knowledge",
            "stored_chunks": chunk_count,
        }

    except Exception:
        logger.exception("Vector database health check failed.")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Vector database is unavailable.",
        )


@router.get("/system")
def system_monitoring(
    current_user=Depends(require_roles("Admin")),
):
    """Return detailed system monitoring information."""

    try:
        chunk_count = get_collection_count()
        vector_status = "healthy"

    except Exception:
        chunk_count = None
        vector_status = "unavailable"

    return {
        "application": settings.app_name,
        "environment": settings.app_env,
        "debug_mode": settings.debug,
        "vector_database": {
            "status": vector_status,
            "stored_chunks": chunk_count,
        },
        "logging": {
            "level": settings.log_level,
            "file_configured": LOG_FILE.exists(),
            "file_path": LOG_FILE.name,
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }
