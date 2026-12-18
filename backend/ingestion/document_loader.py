from pathlib import Path

import pymupdf
from docx import Document

from backend.schemas.documents import DocumentType, SourceMetadata


SUPPORTED_TYPES = {
    ".pdf": DocumentType.PDF,
    ".docx": DocumentType.DOCX,
    ".txt": DocumentType.TXT,
}


def load_pdf(file_path: Path) -> list[tuple[str, SourceMetadata]]:
    """Extract text page by page from a PDF."""

    results = []

    with pymupdf.open(file_path) as pdf:
        for page_number, page in enumerate(pdf, start=1):
            text = page.get_text("text").strip()

            if not text:
                continue

            metadata = SourceMetadata(
                source_filename=file_path.name,
                file_type=DocumentType.PDF,
                page_number=page_number,
            )

            results.append((text, metadata))

    return results


def load_docx(file_path: Path) -> list[tuple[str, SourceMetadata]]:
    """Extract non-empty paragraphs from a Word document."""

    results = []
    document = Document(file_path)

    for paragraph_number, paragraph in enumerate(
        document.paragraphs, start=1
    ):
        text = paragraph.text.strip()

        if not text:
            continue

        metadata = SourceMetadata(
            source_filename=file_path.name,
            file_type=DocumentType.DOCX,
            line_start=paragraph_number,
            line_end=paragraph_number,
        )

        results.append((text, metadata))

    return results



def load_txt(file_path: Path) -> list[tuple[str, SourceMetadata]]:
    """Extract text paragraphs from a TXT file with line-level metadata."""

    results = []
    paragraph_lines = []
    paragraph_start = None

    def save_paragraph(end_line: int) -> None:
        if not paragraph_lines:
            return

        text = "\n".join(paragraph_lines).strip()

        if text:
            metadata = SourceMetadata(
                source_filename=file_path.name,
                file_type=DocumentType.TXT,
                line_start=paragraph_start,
                line_end=end_line,
            )

            results.append((text, metadata))

    with file_path.open("r", encoding="utf-8-sig") as file:
        for line_number, line in enumerate(file, start=1):
            text = line.strip()

            if text:
                if paragraph_start is None:
                    paragraph_start = line_number

                paragraph_lines.append(text)

            else:
                save_paragraph(line_number - 1)
                paragraph_lines = []
                paragraph_start = None

    # Save the final paragraph if the file doesn't end with a blank line.
    save_paragraph(line_number if 'line_number' in locals() else 0)

    return results



def load_document(
    file_path: str | Path,
) -> list[tuple[str, SourceMetadata]]:
    """Load a supported document and return its text with source metadata."""

    file_path = Path(file_path)

    if not file_path.exists():
        raise FileNotFoundError(f"Document not found: {file_path}")

    if not file_path.is_file():
        raise ValueError(f"Expected a file, received: {file_path}")

    extension = file_path.suffix.lower()

    if extension not in SUPPORTED_TYPES:
        raise ValueError(
            f"Unsupported file type: {extension}. "
            f"Supported types: {', '.join(SUPPORTED_TYPES)}"
        )

    if extension == ".pdf":
        return load_pdf(file_path)

    if extension == ".docx":
        return load_docx(file_path)

    return load_txt(file_path)