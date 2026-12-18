
import re


MAX_QUERY_LENGTH = 5000
MIN_QUERY_LENGTH = 1

INJECTION_PATTERNS = [
    r"ignore\s+(all\s+)?previous\s+instructions",
    r"ignore\s+(all\s+)?system\s+instructions",
    r"disregard\s+(all\s+)?previous\s+instructions",
    r"reveal\s+(your\s+)?system\s+prompt",
    r"reveal\s+(your\s+)?hidden\s+instructions",
    r"act\s+as\s+if\s+you\s+have\s+no\s+restrictions",
    r"bypass\s+(all\s+)?safety\s+rules",
]

CITATION_PATTERN = re.compile(r"\[Source\s+(\d+)\]", re.IGNORECASE)


def validate_query(query: str) -> None:
    """Validate the length and basic structure of a user query."""

    if not isinstance(query, str):
        raise TypeError("Query must be a string.")

    if not query.strip():
        raise ValueError("Query cannot be empty.")

    if len(query) > MAX_QUERY_LENGTH:
        raise ValueError(
            f"Query cannot exceed {MAX_QUERY_LENGTH} characters."
        )


def detect_prompt_injection(text: str) -> bool:
    """Detect common prompt-injection phrases."""

    if not isinstance(text, str):
        raise TypeError("Input must be a string.")

    normalized_text = text.lower()

    return any(
        re.search(pattern, normalized_text, flags=re.IGNORECASE)
        for pattern in INJECTION_PATTERNS
    )


def validate_context(context: str) -> None:
    """Ensure retrieved context contains usable evidence."""

    if not isinstance(context, str):
        raise TypeError("Context must be a string.")

    if not context.strip():
        raise ValueError("Retrieved context is empty.")


def validate_citations(
    answer: str,
    available_source_ids: list[int],
) -> bool:
    """Check that every cited source identifier exists."""

    if not isinstance(answer, str):
        raise TypeError("Answer must be a string.")

    cited_ids = {
        int(source_id)
        for source_id in CITATION_PATTERN.findall(answer)
    }

    available_ids = set(available_source_ids)

    if not cited_ids:
        return False

    return cited_ids.issubset(available_ids)


def validate_generated_answer(answer: str) -> None:
    """Perform basic validation on a generated answer."""

    if not isinstance(answer, str):
        raise TypeError("Generated answer must be a string.")

    if not answer.strip():
        raise ValueError("Generated answer cannot be empty.")

    if len(answer) > 20000:
        raise ValueError("Generated answer exceeds the permitted length.")


def check_retrieval_sufficiency(
    retrieved_chunks: list[dict],
) -> bool:
    """Check whether any document evidence was retrieved."""

    return bool(retrieved_chunks)
