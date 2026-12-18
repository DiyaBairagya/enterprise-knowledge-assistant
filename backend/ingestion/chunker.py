
from dataclasses import dataclass


@dataclass(frozen=True)
class ChunkingConfig:
    """Configuration for splitting documents into chunks."""

    chunk_size: int = 800
    chunk_overlap: int = 120

    def __post_init__(self):
        if self.chunk_size <= 0:
            raise ValueError("Chunk size must be greater than zero.")

        if self.chunk_overlap < 0:
            raise ValueError("Chunk overlap cannot be negative.")

        if self.chunk_overlap >= self.chunk_size:
            raise ValueError("Chunk overlap must be smaller than chunk size.")


def chunk_text(
    text: str,
    config: ChunkingConfig | None = None,
) -> list[str]:
    """Split text into overlapping chunks without losing content."""

    if not isinstance(text, str):
        raise TypeError("Input text must be a string.")

    text = text.strip()

    if not text:
        return []

    config = config or ChunkingConfig()

    if len(text) <= config.chunk_size:
        return [text]

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + config.chunk_size, len(text))

        # Prefer ending at a word boundary.
        if end < len(text):
            boundary = text.rfind(" ", start, end)

            if boundary > start:
                end = boundary

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - config.chunk_overlap

    return chunks
