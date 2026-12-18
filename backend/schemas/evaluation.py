
from uuid import uuid4

from pydantic import BaseModel, ConfigDict, Field


class EvaluationSample(BaseModel):
    """One question and its expected answer for evaluation."""

    model_config = ConfigDict(extra="forbid")

    sample_id: str = Field(
        default_factory=lambda: str(uuid4())
    )
    question: str = Field(min_length=1)
    expected_answer: str = Field(min_length=1)
    relevant_documents: list[str] = Field(default_factory=list)


class EvaluationResult(BaseModel):
    """Evaluation metrics for one assistant response."""

    model_config = ConfigDict(extra="forbid")

    sample_id: str = Field(min_length=1)

    answer_relevance: float = Field(ge=0, le=1)
    faithfulness: float = Field(ge=0, le=1)
    citation_correctness: float = Field(ge=0, le=1)
    retrieval_precision: float = Field(ge=0, le=1)

    latency_ms: float = Field(ge=0)

    passed: bool
    failure_reasons: list[str] = Field(default_factory=list)


class EvaluationReport(BaseModel):
    """Aggregated results for an evaluation run."""

    model_config = ConfigDict(extra="forbid")

    total_samples: int = Field(ge=0)
    passed_samples: int = Field(ge=0)

    average_answer_relevance: float = Field(ge=0, le=1)
    average_faithfulness: float = Field(ge=0, le=1)
    average_citation_correctness: float = Field(ge=0, le=1)
    average_retrieval_precision: float = Field(ge=0, le=1)

    average_latency_ms: float = Field(ge=0)
    pass_rate: float = Field(ge=0, le=1)
