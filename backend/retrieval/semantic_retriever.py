from backend.core.config import settings
from backend.embeddings.embedding_model import generate_embedding
from backend.schemas.users import UserContext
from backend.vector_store.chroma_store import get_collection


def retrieve_relevant_chunks(
    query: str,
    user: UserContext,
    top_k: int = 5,
) -> list[dict]:
    """Retrieve distinct, semantically relevant authorized chunks."""

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    collection = get_collection()

    collection_count = collection.count()

    if collection_count == 0:
        return []

    query_embedding = generate_embedding(query)

    candidate_limit = min(
        max(top_k * settings.retrieval_candidate_multiplier, 20),
        collection_count,
    )

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=candidate_limit,
        where={"department": user.department},
        include=["documents", "metadatas", "distances"],
    )

    retrieved_chunks = []
    seen_content = set()

    for index, metadata in enumerate(results["metadatas"][0]):
        allowed_roles = {
            role.strip()
            for role in metadata.get("allowed_roles", "").split(",")
            if role.strip()
        }

        # Enforce role-based access before returning content.
        if user.role not in allowed_roles:
            continue

        chunk_text = results["documents"][0][index]
        normalized_text = " ".join(chunk_text.lower().split())

        # Avoid repeated passages from duplicate document uploads.
        if normalized_text in seen_content:
            continue

        seen_content.add(normalized_text)

        retrieved_chunks.append({
            "chunk_id": results["ids"][0][index],
            "text": chunk_text,
            "metadata": metadata,
            "distance": results["distances"][0][index],
        })

        if len(retrieved_chunks) >= top_k:
            break

    return retrieved_chunks
