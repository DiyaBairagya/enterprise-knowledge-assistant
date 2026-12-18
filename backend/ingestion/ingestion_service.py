
import hashlib
from pathlib import Path
from uuid import uuid4

import pandas as pd

from backend.ingestion.document_loader import load_document
from backend.ingestion.structured_loader import load_structured_document
from backend.ingestion.text_processor import clean_text
from backend.ingestion.chunker import ChunkingConfig, chunk_text

from backend.schemas.documents import (
    DocumentChunk,
    DocumentType,
    SourceMetadata,
)


def calculate_file_hash(file_path: Path) -> str:
    """Calculate SHA-256 hash of a source file."""

    sha256 = hashlib.sha256()

    with file_path.open("rb") as file:
        for block in iter(lambda: file.read(8192), b""):
            sha256.update(block)

    return sha256.hexdigest()


def ingest_unstructured_document(
    file_path: str | Path,
    department: str,
    allowed_roles: list[str],
    chunking_config: ChunkingConfig | None = None,
) -> list[DocumentChunk]:
    """Load, clean, and chunk an unstructured document."""

    file_path = Path(file_path)

    extracted_segments = load_document(file_path)
    file_hash = calculate_file_hash(file_path)
    document_id = str(uuid4())

    chunks = []

    for text, source_metadata in extracted_segments:
        cleaned_text = clean_text(text)

        if not cleaned_text:
            continue

        text_chunks = chunk_text(cleaned_text, chunking_config)

        for chunk_index, chunk in enumerate(text_chunks):
            chunks.append(
                DocumentChunk(
                    chunk_id=str(uuid4()),
                    document_id=document_id,
                    text=chunk,
                    source=source_metadata,
                    chunk_index=len(chunks),
                    department=department,
                    allowed_roles=allowed_roles,
                    file_hash=file_hash,
                )
            )

    return chunks


def ingest_structured_document(
    file_path: str | Path,
    department: str,
    allowed_roles: list[str],
) -> list[DocumentChunk]:
    """Convert structured rows into validated document chunks."""

    file_path = Path(file_path)

    sheets = load_structured_document(file_path)
    file_hash = calculate_file_hash(file_path)
    document_id = str(uuid4())

    chunks = []

    for sheet_name, dataframe in sheets.items():
        for row_index, row in dataframe.iterrows():
            row_number = int(row_index) + 2

            row_text = "; ".join(
                f"{column}: {value}"
                for column, value in row.items()
                if pd.notna(value)
            )

            cleaned_text = clean_text(row_text)

            if not cleaned_text:
                continue

            source_metadata = SourceMetadata(
                source_filename=file_path.name,
                file_type=(
                    DocumentType.CSV
                    if file_path.suffix.lower() == ".csv"
                    else DocumentType.XLSX
                ),
                sheet_name=sheet_name,
                row_start=row_number,
                row_end=row_number,
            )

            chunks.append(
                DocumentChunk(
                    chunk_id=str(uuid4()),
                    document_id=document_id,
                    text=cleaned_text,
                    source=source_metadata,
                    chunk_index=len(chunks),
                    department=department,
                    allowed_roles=allowed_roles,
                    file_hash=file_hash,
                )
            )

    return chunks
