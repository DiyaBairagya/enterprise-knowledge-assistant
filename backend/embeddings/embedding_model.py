
from functools import lru_cache

from sentence_transformers import SentenceTransformer

from backend.core.config import settings


@lru_cache(maxsize=1)
def get_embedding_model() -> SentenceTransformer:
    """Load and cache the sentence-transformer model."""

    return SentenceTransformer(
        settings.embedding_model,
        device="cpu",
    )


def generate_embeddings(texts: list[str]) -> list[list[float]]:
    """Convert a list of text strings into embedding vectors."""

    if not texts:
        return []

    if not all(isinstance(text, str) and text.strip() for text in texts):
        raise ValueError("All input texts must be non-empty strings.")

    model = get_embedding_model()

    embeddings = model.encode(
        texts,
        convert_to_numpy=True,
        normalize_embeddings=True,
        show_progress_bar=False,
    )

    return embeddings.tolist()


def generate_embedding(text: str) -> list[float]:
    """Generate an embedding for a single text string."""

    return generate_embeddings([text])[0]
