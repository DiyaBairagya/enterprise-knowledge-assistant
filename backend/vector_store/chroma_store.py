
from functools import lru_cache
from pathlib import Path

import chromadb

from backend.core.config import settings
from backend.schemas.documents import DocumentChunk


COLLECTION_NAME = "enterprise_knowledge"


def serialize_chunk_metadata(chunk: DocumentChunk) -> dict:
    """Convert application metadata into ChromaDB-compatible values."""

    source = chunk.source

    metadata = {
        "document_id": chunk.document_id,
        "source_filename": source.source_filename,
        "file_type": source.file_type.value,
        "chunk_index": chunk.chunk_index,
        "department": chunk.department,
        "allowed_roles": ",".join(chunk.allowed_roles),
        "file_hash": chunk.file_hash,
    }

    optional_fields = {
        "page_number": source.page_number,
        "section_heading": source.section_heading,
        "line_start": source.line_start,
        "line_end": source.line_end,
        "sheet_name": source.sheet_name,
        "row_start": source.row_start,
        "row_end": source.row_end,
    }

    for key, value in optional_fields.items():
        if value is not None:
            metadata[key] = value

    return metadata


@lru_cache(maxsize=1)
def get_chroma_client():
    """Create and cache the persistent ChromaDB client."""

    storage_path = Path(settings.vector_db_path)
    storage_path.mkdir(parents=True, exist_ok=True)

    return chromadb.PersistentClient(path=str(storage_path))


@lru_cache(maxsize=1)
def get_collection():
    """Get or create the enterprise knowledge collection."""

    client = get_chroma_client()

    return client.get_or_create_collection(
        name=COLLECTION_NAME,
        metadata={"hnsw:space": "cosine"},
    )


def add_chunks(
    chunks: list[DocumentChunk],
    embeddings: list[list[float]],
) -> int:
    """Store document chunks and their embeddings."""

    if not chunks:
        return 0

    if len(chunks) != len(embeddings):
        raise ValueError(
            "Number of chunks must match number of embeddings."
        )

    collection = get_collection()

    for chunk, embedding in zip(chunks, embeddings):
        if not embedding:
            raise ValueError("Embedding vectors cannot be empty.")

    collection.upsert(
        ids=[chunk.chunk_id for chunk in chunks],
        documents=[chunk.text for chunk in chunks],
        embeddings=embeddings,
        metadatas=[
            serialize_chunk_metadata(chunk)
            for chunk in chunks
        ],
    )

    return len(chunks)


def get_collection_count() -> int:
    """Return the number of stored chunks."""

    return get_collection().count()


def delete_document(document_id: str) -> int:
    """Delete all chunks belonging to a document."""

    collection = get_collection()

    existing = collection.get(
        where={"document_id": document_id},
        include=[],
    )

    chunk_ids = existing["ids"]

    if chunk_ids:
        collection.delete(ids=chunk_ids)

    return len(chunk_ids)
