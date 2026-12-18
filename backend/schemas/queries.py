from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class QueryType(str, Enum):
    SEMANTIC = "semantic"
    STRUCTURED = "structured"
    HYBRID = "hybrid"


class FilterOperator(str, Enum):
    EQ = "eq"
    NE = "ne"
    GT = "gt"
    GTE = "gte"
    LT = "lt"
    LTE = "lte"
    CONTAINS = "contains"
    IN = "in"


class StructuredOperation(str, Enum):
    FILTER = "filter"
    COUNT = "count"
    SUM = "sum"
    AVERAGE = "average"
    MIN = "min"
    MAX = "max"
    GROUP_BY = "group_by"


class StructuredFilter(BaseModel):
    """A validated condition applied to structured data."""

    model_config = ConfigDict(extra="forbid")

    column: str = Field(min_length=1)
    operator: FilterOperator
    value: str | int | float | bool | list[str | int | float | bool]


class QueryRequest(BaseModel):
    """Question submitted by a user."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(min_length=1, max_length=5000)


class QueryPlan(BaseModel):
    """Execution plan produced by the query router."""

    model_config = ConfigDict(extra="forbid")

    query_type: QueryType
    requires_retrieval: bool = True

    structured_operation: StructuredOperation | None = None
    dataset_id: str | None = None
    column: str | None = None

    filters: list[StructuredFilter] = Field(default_factory=list)
    group_by: list[str] = Field(default_factory=list)