
from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, ConfigDict


class DocumentType(str, Enum):
    PDF = "pdf"
    DOCX = "docx"
    TXT = "txt"
    CSV = "csv"
    XLSX = "xlsx"


class SourceMetadata(BaseModel):
    """Original location of extracted document content."""

    model_config = ConfigDict(extra="forbid")

    source_filename: str = Field(min_length=1)
    file_type: DocumentType

    # PDF / Word source information
    page_number: Optional[int] = Field(default=None, ge=1)
    section_heading: Optional[str] = None
    line_start: Optional[int] = Field(default=None, ge=1)
    line_end: Optional[int] = Field(default=None, ge=1)

    # Excel source information
    sheet_name: Optional[str] = None
    row_start: Optional[int] = Field(default=None, ge=1)
    row_end: Optional[int] = Field(default=None, ge=1)


class DocumentChunk(BaseModel):
    """Standard application representation of a document chunk."""

    model_config = ConfigDict(extra="forbid")

    chunk_id: str = Field(min_length=1)
    document_id: str = Field(min_length=1)
    text: str = Field(min_length=1)

    source: SourceMetadata

    chunk_index: int = Field(ge=0)

    department: str = Field(min_length=1)
    allowed_roles: list[str] = Field(default_factory=list)

    file_hash: str = Field(min_length=1)


class DocumentRecord(BaseModel):
    """Metadata representing an uploaded source document."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(min_length=1)
    filename: str = Field(min_length=1)
    file_type: DocumentType

    file_hash: str = Field(min_length=1)
    file_size_bytes: int = Field(gt=0)

    department: str = Field(min_length=1)
    allowed_roles: list[str] = Field(default_factory=list)

    total_chunks: int = Field(default=0, ge=0)


class IngestionResult(BaseModel):
    """Summary returned after document ingestion."""

    document_id: str
    filename: str

    total_chunks: int = Field(ge=0)
    status: str

    message: Optional[str] = None
