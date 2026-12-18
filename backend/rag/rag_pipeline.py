
import re
from time import perf_counter

from backend.core.observability import trace_operation
from backend.rag.guardrails import (
    check_user_input,
    check_assistant_output,
)
from backend.rag.query_router import create_query_plan
from backend.rag.gemini_provider import GeminiProvider
from backend.rag.llm_provider import LLMProvider
from backend.rag.prompt_templates import build_semantic_prompt
from backend.rag.citation_handler import select_citations
from backend.retrieval.semantic_retriever import (
    retrieve_relevant_chunks,
)
from backend.schemas.documents import (
    DocumentChunk,
    DocumentType,
    SourceMetadata,
)
from backend.schemas.responses import ChatResponse
from backend.schemas.users import UserContext


def _convert_to_document_chunks(
    retrieved_chunks: list[dict],
) -> list[DocumentChunk]:
    """Convert retrieved ChromaDB results into validated chunks."""

    document_chunks = []

    for item in retrieved_chunks:
        metadata = item["metadata"]

        source = SourceMetadata(
            source_filename=metadata["source_filename"],
            file_type=DocumentType(metadata["file_type"]),
            page_number=metadata.get("page_number"),
            section_heading=metadata.get("section_heading"),
            line_start=metadata.get("line_start"),
            line_end=metadata.get("line_end"),
            sheet_name=metadata.get("sheet_name"),
            row_start=metadata.get("row_start"),
            row_end=metadata.get("row_end"),
        )

        chunk = DocumentChunk(
            chunk_id=item["chunk_id"],
            document_id=metadata["document_id"],
            text=item["text"],
            source=source,
            chunk_index=metadata["chunk_index"],
            department=metadata["department"],
            allowed_roles=[
                role.strip()
                for role in metadata.get("allowed_roles", "").split(",")
                if role.strip()
            ],
            file_hash=metadata["file_hash"],
        )

        document_chunks.append(chunk)

    return document_chunks


def _format_context(
    chunks: list[DocumentChunk],
) -> str:
    """Format retrieved chunks with identifiable source references."""

    context_parts = []

    for index, chunk in enumerate(chunks, start=1):
        source = chunk.source

        location = source.source_filename

        if source.page_number is not None:
            location += f", Page {source.page_number}"

        if source.section_heading:
            location += f", Section: {source.section_heading}"

        if source.line_start is not None:
            location += f", Lines {source.line_start}-{source.line_end}"

        if source.sheet_name:
            location += f", Sheet: {source.sheet_name}"

        if source.row_start is not None:
            location += f", Rows {source.row_start}-{source.row_end}"

        context_parts.append(
            f"[Source {index}: {location}]\n{chunk.text}"
        )

    return "\n\n".join(context_parts)


def _is_answerable(
    answer: str,
    citations: list,
) -> bool:
    """Check whether the response contains cited, useful information."""

    if not answer.strip() or not citations:
        return False

    normalized_answer = answer.strip().lower()

    full_refusal_phrases = [
        "i could not find relevant information",
        "i cannot find a reliable answer",
        "i cannot answer this question",
        "the available documents do not provide an answer",
    ]

    if any(
        normalized_answer.startswith(phrase)
        for phrase in full_refusal_phrases
    ):
        return False

    return True


def _run_rag_pipeline(
    query: str,
    user: UserContext,
    top_k: int = 5,
    provider: LLMProvider | None = None,
) -> ChatResponse:
    """Execute the semantic retrieval-augmented generation pipeline."""

    start_time = perf_counter()

    # Validate query and retrieval parameters.
    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if top_k <= 0:
        raise ValueError("top_k must be greater than zero.")

    # Step 0: Check user input with NeMo Guardrails.
    input_decision = check_user_input(query)

    if not input_decision.allowed:
        latency_ms = (perf_counter() - start_time) * 1000

        return ChatResponse(
            answer=(
                "Your request was blocked by the input security "
                "guardrail. Please rephrase your question."
            ),
            citations=[],
            is_answerable=False,
            query_type="blocked",
            retrieved_chunks=0,
            latency_ms=latency_ms,
        )

    # Step 1: Route the query.
    query_plan = create_query_plan(query)

    if query_plan.query_type != query_plan.query_type.SEMANTIC:
        raise NotImplementedError(
            "Structured and hybrid pipeline execution "
            "will be connected through the dataset service."
        )

    # Step 2: Retrieve authorized document chunks.
    retrieved_results = retrieve_relevant_chunks(
        query=query,
        user=user,
        top_k=top_k,
    )

    # Step 3: Handle questions with no retrieved evidence.
    if not retrieved_results:
        latency_ms = (perf_counter() - start_time) * 1000

        return ChatResponse(
            answer=(
                "I could not find relevant information in the "
                "available documents to answer your question."
            ),
            citations=[],
            is_answerable=False,
            query_type=query_plan.query_type.value,
            retrieved_chunks=0,
            latency_ms=latency_ms,
        )

    # Step 4: Convert results into validated document chunks.
    document_chunks = _convert_to_document_chunks(
        retrieved_results
    )

    # Step 5: Prepare the context and prompt.
    context = _format_context(document_chunks)

    prompt = build_semantic_prompt(
        question=query,
        context=context,
    )

    # Step 6: Generate an answer using the LLM.
    llm_provider = provider or GeminiProvider()

    answer = llm_provider.generate(
        prompt=prompt,
        temperature=0.2,
        max_output_tokens=2048,
    )

    # Step 7: Check generated output with NeMo Guardrails.
    output_decision = check_assistant_output(answer)

    if not output_decision.allowed:
        latency_ms = (perf_counter() - start_time) * 1000

        return ChatResponse(
            answer=(
                "The generated response was blocked by the "
                "output security guardrail."
            ),
            citations=[],
            is_answerable=False,
            query_type=query_plan.query_type.value,
            retrieved_chunks=len(document_chunks),
            latency_ms=latency_ms,
        )

    # Step 8: Extract referenced source IDs from the answer.
    source_ids = [
        int(match)
        for match in re.findall(
            r"Source\s+(\d+)",
            answer,
            flags=re.IGNORECASE,
        )
    ]

    # Step 9: Select only citations referenced in the answer.
    citations = select_citations(
        chunks=document_chunks,
        source_ids=source_ids,
    )

    # Step 10: Calculate response latency.
    latency_ms = (perf_counter() - start_time) * 1000

    return ChatResponse(
        answer=answer,
        citations=citations,
        is_answerable=_is_answerable(
            answer=answer,
            citations=citations,
        ),
        query_type=query_plan.query_type.value,
        retrieved_chunks=len(document_chunks),
        latency_ms=latency_ms,
    )


def run_rag_pipeline(
    query: str,
    user: UserContext,
    top_k: int = 5,
    provider: LLMProvider | None = None,
) -> ChatResponse:
    """Execute RAG with LangSmith operational tracing."""

    with trace_operation(
        name="enterprise_rag_pipeline",
        metadata={
            "top_k": top_k,
            "pipeline": "semantic",
        },
    ) as trace:

        response = _run_rag_pipeline(
            query=query,
            user=user,
            top_k=top_k,
            provider=provider,
        )

        trace["outputs"] = {
            "status": "completed",
            "query_type": response.query_type,
            "retrieved_chunks": response.retrieved_chunks,
            "citation_count": len(response.citations),
            "is_answerable": response.is_answerable,
            "latency_ms": round(response.latency_ms, 2),
        }

        return response

