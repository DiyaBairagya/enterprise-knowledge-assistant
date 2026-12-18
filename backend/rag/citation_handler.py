

from backend.schemas.documents import DocumentChunk
from backend.schemas.responses import Citation


def create_citation(
    chunk: DocumentChunk,
    source_id: int = 1,
) -> Citation:
    """Create a citation while preserving its original source ID."""

    source = chunk.source

    return Citation(
        source_id=source_id,
        source_filename=source.source_filename,
        file_type=source.file_type.value,
        page_number=source.page_number,
        section_heading=source.section_heading,
        line_start=source.line_start,
        line_end=source.line_end,
        sheet_name=source.sheet_name,
        row_start=source.row_start,
        row_end=source.row_end,
        excerpt=chunk.text[:500],
    )


def create_citations(
    chunks: list[DocumentChunk],
) -> list[Citation]:
    """Create citations while preserving chunk positions."""

    return [
        create_citation(chunk, source_id=index)
        for index, chunk in enumerate(chunks, start=1)
    ]


def format_citations(
    citations: list[Citation],
) -> list[dict]:
    """Convert citation models into dictionaries."""

    return [
        citation.model_dump(exclude_none=True)
        for citation in citations
    ]


def select_citations(
    chunks: list[DocumentChunk],
    source_ids: list[int],
) -> list[Citation]:
    """Select citations without changing their original source IDs."""

    selected_citations = []

    for source_id in dict.fromkeys(source_ids):
        if 1 <= source_id <= len(chunks):
            selected_citations.append(
                create_citation(
                    chunk=chunks[source_id - 1],
                    source_id=source_id,
                )
            )

    return selected_citations

