
import re

from backend.schemas.queries import (
    QueryPlan,
    QueryType,
    StructuredOperation,
)


STRUCTURED_KEYWORDS = {
    "number of": StructuredOperation.COUNT,
    "how many": StructuredOperation.COUNT,
    "count": StructuredOperation.COUNT,
    "total": StructuredOperation.SUM,
    "sum": StructuredOperation.SUM,
    "combined": StructuredOperation.SUM,
    "average": StructuredOperation.AVERAGE,
    "mean": StructuredOperation.AVERAGE,
    "minimum value": StructuredOperation.MIN,
    "minimum": StructuredOperation.MIN,
    "lowest": StructuredOperation.MIN,
    "maximum value": StructuredOperation.MAX,
    "maximum": StructuredOperation.MAX,
    "highest": StructuredOperation.MAX,
}

# Terms that indicate a question about tabular or dataset information.
DATASET_INDICATORS = {
    "customer", "customers",
    "transaction", "transactions",
    "order", "orders",
    "product", "products",
    "record", "records",
    "row", "rows",
    "entry", "entries",
    "salary", "salaries",
    "revenue", "sales",
    "expense", "expenses",
    "department", "departments",
    "invoice", "invoices",
    "payment", "payments",
    "dataset", "table", "spreadsheet",
    "column", "columns",
}

HYBRID_KEYWORDS = {
    "summarize",
    "summary",
    "explain",
    "according to",
    "based on",
    "compare",
    "comparison",
    "why",
    "describe",
}


def _contains_keyword(query: str, keyword: str) -> bool:
    """Check for a keyword or phrase without matching partial words."""

    pattern = rf"(?<!\w){re.escape(keyword)}(?!\w)"
    return re.search(pattern, query, flags=re.IGNORECASE) is not None



def _has_dataset_context(query: str) -> bool:
    """Check whether the numerical operation targets tabular data."""

    operation_pattern = (
        r"\b(?:how many|number of|count|average|mean|"
        r"total|sum|combined|minimum|minimum value|lowest|"
        r"maximum|maximum value|highest)\b"
        r"(?:\s+of)?\s+"
    )

    match = re.search(operation_pattern, query, flags=re.IGNORECASE)

    if not match:
        return False

    # Inspect only the first three words after the operation.
    remaining_words = query[match.end():].split()[:3]

    return any(
        _contains_keyword(" ".join(remaining_words), indicator)
        for indicator in DATASET_INDICATORS
    )

    


def classify_query(query: str) -> QueryType:
    """Classify a question as semantic, structured, or hybrid."""

    if not isinstance(query, str) or not query.strip():
        raise ValueError("Query cannot be empty.")

    normalized_query = query.strip().lower()

    has_dataset_context = _has_dataset_context(normalized_query)

    has_structured_intent = (
        has_dataset_context
        and any(
            _contains_keyword(normalized_query, keyword)
            for keyword in STRUCTURED_KEYWORDS
        )
    )

    has_hybrid_intent = any(
        _contains_keyword(normalized_query, keyword)
        for keyword in HYBRID_KEYWORDS
    )

    if has_structured_intent and has_hybrid_intent:
        return QueryType.HYBRID

    if has_structured_intent:
        return QueryType.STRUCTURED

    return QueryType.SEMANTIC


def create_query_plan(query: str) -> QueryPlan:
    """Create a validated query execution plan."""

    query_type = classify_query(query)

    structured_operation = None

    if query_type in {QueryType.STRUCTURED, QueryType.HYBRID}:
        normalized_query = query.strip().lower()

        matched_operations = [
            (keyword, operation)
            for keyword, operation in STRUCTURED_KEYWORDS.items()
            if _contains_keyword(normalized_query, keyword)
        ]

        # Prefer the longest matching phrase.
        if matched_operations:
            matched_operations.sort(
                key=lambda item: len(item[0]),
                reverse=True,
            )
            structured_operation = matched_operations[0][1]

    return QueryPlan(
        query_type=query_type,
        requires_retrieval=True,
        structured_operation=structured_operation,
    )
