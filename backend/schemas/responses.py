
from pydantic import BaseModel, ConfigDict, Field


class Citation(BaseModel):
    """Source reference supporting a generated answer."""

    model_config = ConfigDict(extra="forbid")

    source_id: int = Field(ge=1)
    source_filename: str = Field(min_length=1)
    file_type: str = Field(min_length=1)

    page_number: int | None = Field(default=None, ge=1)
    section_heading: str | None = None
    line_start: int | None = Field(default=None, ge=1)
    line_end: int | None = Field(default=None, ge=1)

    sheet_name: str | None = None
    row_start: int | None = Field(default=None, ge=1)
    row_end: int | None = Field(default=None, ge=1)

    excerpt: str = Field(min_length=1)


class ChatResponse(BaseModel):
    """Complete response returned by the knowledge assistant."""

    model_config = ConfigDict(extra="forbid")

    answer: str
    citations: list[Citation] = Field(default_factory=list)

    is_answerable: bool
    query_type: str

    retrieved_chunks: int = Field(ge=0)
    latency_ms: float = Field(ge=0)
