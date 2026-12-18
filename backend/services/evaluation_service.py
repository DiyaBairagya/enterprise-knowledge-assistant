
import re

from backend.schemas.evaluation import (
    EvaluationResult,
    EvaluationSample,
    EvaluationReport,
)
from backend.schemas.responses import ChatResponse


STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were",
    "to", "of", "in", "on", "for", "and", "or",
    "with", "by", "from", "that", "this", "it",
    "as", "at", "be", "has", "have", "had",
    "do", "does", "did", "will", "would", "can",
    "could", "should", "their", "they", "them",
    "we", "you", "your", "our", "what", "how",
}


def _tokenize(text: str) -> set[str]:
    """Convert text into a set of meaningful lowercase terms."""

    tokens = re.findall(r"\b[a-zA-Z0-9]+\b", text.lower())

    return {
        token
        for token in tokens
        if token not in STOPWORDS
    }


def _calculate_overlap(
    reference: str,
    candidate: str,
) -> float:
    """Calculate Jaccard similarity between two text inputs."""

    reference_tokens = _tokenize(reference)
    candidate_tokens = _tokenize(candidate)

    if not reference_tokens or not candidate_tokens:
        return 0.0

    intersection = reference_tokens.intersection(candidate_tokens)
    union = reference_tokens.union(candidate_tokens)

    return len(intersection) / len(union)


def calculate_answer_relevance(
    expected_answer: str,
    generated_answer: str,
) -> float:
    """Measure lexical overlap with the expected answer."""

    return _calculate_overlap(
        expected_answer,
        generated_answer,
    )


def calculate_faithfulness(
    generated_answer: str,
    retrieved_context: str,
) -> float:
    """Measure how much of the answer's vocabulary appears in context."""

    answer_tokens = _tokenize(generated_answer)
    context_tokens = _tokenize(retrieved_context)

    if not answer_tokens:
        return 0.0

    supported_tokens = answer_tokens.intersection(context_tokens)

    return len(supported_tokens) / len(answer_tokens)


def calculate_citation_correctness(
    response: ChatResponse,
    relevant_documents: list[str],
) -> float:
    """Check whether cited filenames match expected relevant documents."""

    if not response.citations:
        return 0.0

    if not relevant_documents:
        return 0.0

    expected_sources = {
        filename.casefold()
        for filename in relevant_documents
    }

    correct_citations = sum(
        1
        for citation in response.citations
        if citation.source_filename.casefold() in expected_sources
    )

    return correct_citations / len(response.citations)


def calculate_retrieval_precision(
    retrieved_chunks: list[dict],
    relevant_documents: list[str],
) -> float:
    """Measure the proportion of retrieved documents that are relevant."""

    if not retrieved_chunks or not relevant_documents:
        return 0.0

    expected_sources = {
        filename.casefold()
        for filename in relevant_documents
    }

    relevant_retrieved = 0

    for chunk in retrieved_chunks:
        metadata = chunk.get("metadata", {})
        source_filename = metadata.get("source_filename", "")

        if source_filename.casefold() in expected_sources:
            relevant_retrieved += 1

    return relevant_retrieved / len(retrieved_chunks)


def evaluate_response(
    sample: EvaluationSample,
    response: ChatResponse,
    retrieved_chunks: list[dict],
) -> EvaluationResult:
    """Evaluate one assistant response against an evaluation sample."""

    retrieved_context = "\n".join(
        chunk.get("text", "")
        for chunk in retrieved_chunks
    )

    answer_relevance = calculate_answer_relevance(
        sample.expected_answer,
        response.answer,
    )

    faithfulness = calculate_faithfulness(
        response.answer,
        retrieved_context,
    )

    citation_correctness = calculate_citation_correctness(
        response,
        sample.relevant_documents,
    )

    retrieval_precision = calculate_retrieval_precision(
        retrieved_chunks,
        sample.relevant_documents,
    )

    failure_reasons = []

    if answer_relevance < 0.5:
        failure_reasons.append("Low answer relevance.")

    if faithfulness < 0.5:
        failure_reasons.append("Low lexical faithfulness.")

    if citation_correctness < 0.5:
        failure_reasons.append("Low citation correctness.")

    if retrieval_precision < 0.5:
        failure_reasons.append("Low retrieval precision.")

    return EvaluationResult(
        sample_id=sample.sample_id,
        answer_relevance=answer_relevance,
        faithfulness=faithfulness,
        citation_correctness=citation_correctness,
        retrieval_precision=retrieval_precision,
        latency_ms=response.latency_ms,
        passed=len(failure_reasons) == 0,
        failure_reasons=failure_reasons,
    )


def generate_evaluation_report(
    results: list[EvaluationResult],
) -> EvaluationReport:
    """Aggregate individual evaluation results into a report."""

    total_samples = len(results)

    if total_samples == 0:
        raise ValueError(
            "At least one evaluation result is required."
        )

    passed_samples = sum(
        1 for result in results if result.passed
    )

    return EvaluationReport(
        total_samples=total_samples,
        passed_samples=passed_samples,
        average_answer_relevance=sum(
            result.answer_relevance for result in results
        ) / total_samples,
        average_faithfulness=sum(
            result.faithfulness for result in results
        ) / total_samples,
        average_citation_correctness=sum(
            result.citation_correctness for result in results
        ) / total_samples,
        average_retrieval_precision=sum(
            result.retrieval_precision for result in results
        ) / total_samples,
        average_latency_ms=sum(
            result.latency_ms for result in results
        ) / total_samples,
        pass_rate=passed_samples / total_samples,
    )
