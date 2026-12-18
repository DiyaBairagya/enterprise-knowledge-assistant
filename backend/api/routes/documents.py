import os
import tempfile
from pathlib import Path

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    HTTPException,
    UploadFile,
    status,
)

from backend.api.dependencies import require_roles
from backend.schemas.documents import IngestionResult
from backend.services.document_service import (
    ingest_document,
    remove_document,
    list_documents,
)

router = APIRouter(
    prefix="/documents",
    tags=["Document Management"],
)

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}
ALLOWED_DEPARTMENTS = {
    "Human Resources",
    "IT",
    "Finance",
    "Administration",
}
ALLOWED_ROLES = {"HR", "IT", "Finance", "Admin"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@router.get("/")
def get_uploaded_documents(
    current_user=Depends(require_roles("Admin")),
):
    """List all documents stored in the enterprise knowledge base."""

    try:
        return list_documents()

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while retrieving documents.",
        ) from error


@router.post("/upload", response_model=IngestionResult)
async def upload_document(
    file: UploadFile = File(...),
    department: str = Form(...),
    allowed_roles: str = Form(...),
    current_user=Depends(require_roles("Admin")),
) -> IngestionResult:
    """Upload and ingest an authorized company document."""

    extension = Path(file.filename or "").suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only PDF, DOCX and TXT files are supported.",
        )

    department = department.strip()

    if department not in ALLOWED_DEPARTMENTS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid department.",
        )

    roles = [role.strip() for role in allowed_roles.split(",") if role.strip()]

    if not roles or not set(roles).issubset(ALLOWED_ROLES):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="One or more access roles are invalid.",
        )

    content = await file.read(MAX_FILE_SIZE + 1)

    if not content:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The uploaded file is empty.",
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="File size must not exceed 10 MB.",
        )

    try:
        original_filename = Path((file.filename or "").replace("\\", "/")).name

        if not original_filename:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid filename.",
            )

        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory) / original_filename

            temporary_path.write_bytes(content)

            return ingest_document(
                file_path=temporary_path,
                department=department,
                allowed_roles=roles,
            )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while ingesting the document.",
        ) from error

    finally:
        await file.close()


@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    current_user=Depends(require_roles("Admin")),
):
    """Delete a document and its stored vector chunks."""

    try:
        deleted_chunks = remove_document(document_id)

        if deleted_chunks == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Document not found.",
            )

        return {
            "message": "Document deleted successfully.",
            "document_id": document_id,
            "deleted_chunks": deleted_chunks,
        }

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while deleting the document.",
        ) from error
