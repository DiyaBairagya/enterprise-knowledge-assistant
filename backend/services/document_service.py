from pathlib import Path

from backend.core.observability import log_event, log_exception
from backend.embeddings.embedding_model import generate_embeddings
from backend.ingestion.ingestion_service import (
    calculate_file_hash,
    ingest_unstructured_document,
)
from backend.schemas.documents import (
    DocumentType,
    IngestionResult,
)
from backend.vector_store.chroma_store import (
    add_chunks,
    delete_document as delete_document_chunks,
    get_collection,
)


SUPPORTED_DOCUMENT_TYPES = {
    ".pdf": DocumentType.PDF,
    ".docx": DocumentType.DOCX,
    ".txt": DocumentType.TXT,
}


def ingest_document(
    file_path: str | Path,
    department: str,
    allowed_roles: list[str],
) -> IngestionResult:
    """Ingest a document while preventing duplicate active uploads."""

    try:
        file_path = Path(file_path)

        if not file_path.exists() or not file_path.is_file():
            raise FileNotFoundError(
                f"Document not found: {file_path}"
            )

        file_type = SUPPORTED_DOCUMENT_TYPES.get(
            file_path.suffix.lower()
        )

        if file_type is None:
            raise ValueError(
                "Unsupported document type. "
                "Supported types: PDF, DOCX and TXT."
            )

        if not department.strip():
            raise ValueError("Department cannot be empty.")

        if not allowed_roles:
            raise ValueError(
                "At least one authorized role must be specified."
            )

        if not all(
            isinstance(role, str) and role.strip()
            for role in allowed_roles
        ):
            raise ValueError("All roles must be non-empty strings.")

        normalized_roles = sorted(set(
            role.strip() for role in allowed_roles
        ))

        file_hash = calculate_file_hash(file_path)
        collection = get_collection()

        # Find existing copies with the same content and department.
        existing = collection.get(
            where={
                "$and": [
                    {"file_hash": file_hash},
                    {"department": department},
                ]
            },
            include=["metadatas"],
        )

        existing_documents = {}

        for metadata in existing["metadatas"]:
            document_id = metadata["document_id"]
            existing_documents[document_id] = metadata

        # Skip ingestion if content and permissions are unchanged.
        if existing_documents:
            for document_id in existing_documents:
                document_records = collection.get(
                    where={"document_id": document_id},
                    include=["metadatas"],
                )

                existing_roles = {
                    tuple(sorted(
                        role.strip()
                        for role in metadata.get(
                            "allowed_roles", ""
                        ).split(",")
                        if role.strip()
                    ))
                    for metadata in document_records["metadatas"]
                }

                if existing_roles == {tuple(normalized_roles)}:
                    metadata = existing_documents[document_id]

                    return IngestionResult(
                        document_id=document_id,
                        filename=metadata["source_filename"],
                        total_chunks=len(document_records["ids"]),
                        status="success",
                        message="Identical document already exists. "
                                "Existing document reused.",
                    )

        # Generate the replacement before deleting existing records.
        chunks = ingest_unstructured_document(
            file_path=file_path,
            department=department,
            allowed_roles=normalized_roles,
        )

        if not chunks:
            raise ValueError(
                "Document processing produced no usable text chunks."
            )

        embeddings = generate_embeddings(
            [chunk.text for chunk in chunks]
        )

        stored_count = add_chunks(
            chunks=chunks,
            embeddings=embeddings,
        )

        if stored_count != len(chunks):
            raise RuntimeError(
                "Not all document chunks were stored successfully."
            )

        # Remove previous versions only after successful storage.
        for document_id in existing_documents:
            delete_document_chunks(document_id)

        result = IngestionResult(
            document_id=chunks[0].document_id,
            filename=file_path.name,
            total_chunks=stored_count,
            status="success",
            message="Document ingested successfully.",
        )

        log_event(
            "DOCUMENT_INGESTION_COMPLETED",
            document_id=result.document_id,
            filename=result.filename,
            total_chunks=result.total_chunks,
            department=department,
        )

        return result

    except Exception as exc:
        log_exception("DOCUMENT_INGESTION_FAILED", exc)
        raise


def remove_document(document_id: str) -> int:
    """Delete all stored chunks belonging to a document."""

    try:
        if not isinstance(document_id, str) or not document_id.strip():
            raise ValueError("Document ID cannot be empty.")

        deleted_count = delete_document_chunks(document_id)

        log_event(
            "DOCUMENT_DELETION_COMPLETED",
            document_id=document_id,
            deleted_chunks=deleted_count,
        )

        return deleted_count

    except Exception as exc:
        log_exception("DOCUMENT_DELETION_FAILED", exc)
        raise
    

def list_documents() -> list[dict]:
    """Return unique uploaded documents from persistent ChromaDB metadata."""

    try:
        collection = get_collection()

        stored = collection.get(include=["metadatas"])

        documents = {}

        for metadata in stored["metadatas"]:
            document_id = metadata.get("document_id")

            if not document_id:
                continue

            if document_id not in documents:
                documents[document_id] = {
                    "document_id": document_id,
                    "filename": metadata["source_filename"],
                    "file_type": metadata["file_type"],
                    "department": metadata["department"],
                    "allowed_roles": [
                        role.strip()
                        for role in metadata.get(
                            "allowed_roles", ""
                        ).split(",")
                        if role.strip()
                    ],
                    "total_chunks": 0,
                    "status": "success",
                }

            documents[document_id]["total_chunks"] += 1

        return sorted(
            documents.values(),
            key=lambda document: document["filename"].lower(),
        )

    except Exception as exc:
        log_exception("DOCUMENT_LIST_FAILED", exc)
        raise
