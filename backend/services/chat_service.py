
from backend.core.observability import log_event, log_exception
from backend.guardrails.safety_checks import (
    validate_query,
    validate_generated_answer,
)
from backend.rag.rag_pipeline import run_rag_pipeline
from backend.schemas.responses import ChatResponse
from backend.schemas.users import UserContext


def process_chat_query(
    query: str,
    user: UserContext,
    top_k: int = 5,
) -> ChatResponse:
    """Process an authenticated user's question through the RAG pipeline."""

    try:
        # Step 1: Validate the incoming query.
        validate_query(query)

        if not isinstance(user, UserContext):
            raise TypeError("A valid authenticated user is required.")

        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")

        # Step 2: Record the request without logging its contents.
        log_event(
            "CHAT_REQUEST_RECEIVED",
            user_id=user.user_id,
            department=user.department,
        )

        # Step 3: Execute the RAG pipeline.
        response = run_rag_pipeline(
            query=query,
            user=user,
            top_k=top_k,
        )

        # Step 4: Validate the generated answer.
        if response.is_answerable:
            validate_generated_answer(response.answer)

        # Step 5: Record successful processing.
        log_event(
            "CHAT_REQUEST_COMPLETED",
            user_id=user.user_id,
            query_type=response.query_type,
            retrieved_chunks=response.retrieved_chunks,
            latency_ms=round(response.latency_ms, 2),
        )

        return response

    except Exception as exc:
        log_exception("CHAT_REQUEST_FAILED", exc)
        raise
