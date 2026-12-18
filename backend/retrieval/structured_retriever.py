
import json

import pandas as pd

from backend.schemas.queries import (
    FilterOperator,
    QueryPlan,
    QueryType,
    StructuredOperation,
)
from backend.schemas.users import UserContext


def _validate_column(dataframe: pd.DataFrame, column: str) -> None:
    """Ensure that a requested column exists in the dataset."""

    if column not in dataframe.columns:
        raise ValueError(f"Column '{column}' does not exist in the dataset.")


def _apply_access_control(
    dataframe: pd.DataFrame,
    user: UserContext,
    dataset_department: str,
    allowed_roles: list[str],
    department_column: str,
) -> pd.DataFrame:
    """Restrict records according to dataset and user permissions."""

    if user.role not in allowed_roles:
        raise PermissionError("You do not have permission to access this dataset.")

    authorized_data = dataframe.copy()

    is_admin = user.role.casefold() == "admin"
    is_shared_dataset = dataset_department.casefold() == "all"

    if not is_admin:
        if not is_shared_dataset:
            if dataset_department.casefold() != user.department.casefold():
                raise PermissionError(
                    "You cannot access data belonging to another department."
                )

        if department_column in authorized_data.columns:
            authorized_data = authorized_data[
                authorized_data[department_column]
                .astype(str)
                .str.casefold()
                == user.department.casefold()
            ]
        elif is_shared_dataset:
            raise PermissionError(
                "Department-level filtering is required for shared datasets."
            )

    return authorized_data


def _apply_filters(
    dataframe: pd.DataFrame,
    filters: list,
) -> pd.DataFrame:
    """Apply validated filters to the authorized dataset."""

    filtered_data = dataframe.copy()

    for condition in filters:
        column = condition.column
        operator = condition.operator
        value = condition.value

        _validate_column(filtered_data, column)

        series = filtered_data[column]

        if operator == FilterOperator.EQ:
            mask = series == value

        elif operator == FilterOperator.NE:
            mask = series != value

        elif operator in {
            FilterOperator.GT,
            FilterOperator.GTE,
            FilterOperator.LT,
            FilterOperator.LTE,
        }:
            numeric_series = pd.to_numeric(series, errors="raise")
            numeric_value = float(value)

            if operator == FilterOperator.GT:
                mask = numeric_series > numeric_value
            elif operator == FilterOperator.GTE:
                mask = numeric_series >= numeric_value
            elif operator == FilterOperator.LT:
                mask = numeric_series < numeric_value
            else:
                mask = numeric_series <= numeric_value

        elif operator == FilterOperator.CONTAINS:
            mask = series.astype("string").str.contains(
                str(value),
                case=False,
                regex=False,
                na=False,
            )

        elif operator == FilterOperator.IN:
            if not isinstance(value, list):
                raise ValueError("'in' operator requires a list of values.")
            mask = series.isin(value)

        else:
            raise ValueError(f"Unsupported filter operator: {operator}")

        filtered_data = filtered_data[mask.fillna(False)]

    return filtered_data


def _to_records(dataframe: pd.DataFrame) -> list[dict]:
    """Convert a DataFrame into JSON-compatible records."""

    json_data = dataframe.to_json(
        orient="records",
        date_format="iso",
    )
    return json.loads(json_data)


def execute_structured_query(
    dataframe: pd.DataFrame,
    query_plan: QueryPlan,
    user: UserContext,
    dataset_department: str,
    allowed_roles: list[str],
    department_column: str = "Department",
) -> dict:
    """Execute a validated structured-data operation."""

    if query_plan.query_type != QueryType.STRUCTURED:
        raise ValueError("Query plan must have type 'structured'.")

    operation = query_plan.structured_operation

    if operation is None:
        raise ValueError("A structured operation must be specified.")

    if dataframe.empty:
        raise ValueError("The dataset is empty.")

    # Apply access control before any filtering or calculations.
    authorized_data = _apply_access_control(
        dataframe=dataframe,
        user=user,
        dataset_department=dataset_department,
        allowed_roles=allowed_roles,
        department_column=department_column,
    )

    # Apply user-requested filters only to authorized records.
    filtered_data = _apply_filters(
        authorized_data,
        query_plan.filters,
    )

    result = None

    if operation == StructuredOperation.FILTER:
        result = _to_records(filtered_data)

    elif operation == StructuredOperation.COUNT:
        if query_plan.column:
            _validate_column(filtered_data, query_plan.column)
            result = int(filtered_data[query_plan.column].count())
        else:
            result = int(len(filtered_data))

    elif operation in {
        StructuredOperation.SUM,
        StructuredOperation.AVERAGE,
        StructuredOperation.MIN,
        StructuredOperation.MAX,
    }:
        if not query_plan.column:
            raise ValueError("A column must be specified for this operation.")

        _validate_column(filtered_data, query_plan.column)

        numeric_values = pd.to_numeric(
            filtered_data[query_plan.column],
            errors="raise",
        )

        if operation == StructuredOperation.SUM:
            result = float(numeric_values.sum())

        elif operation == StructuredOperation.AVERAGE:
            result = (
                float(numeric_values.mean())
                if not numeric_values.empty
                else None
            )

        elif operation == StructuredOperation.MIN:
            result = (
                float(numeric_values.min())
                if not numeric_values.empty
                else None
            )

        elif operation == StructuredOperation.MAX:
            result = (
                float(numeric_values.max())
                if not numeric_values.empty
                else None
            )

    elif operation == StructuredOperation.GROUP_BY:
        if not query_plan.group_by:
            raise ValueError("At least one grouping column must be specified.")

        for column in query_plan.group_by:
            _validate_column(filtered_data, column)

        grouped_data = (
            filtered_data
            .groupby(query_plan.group_by, dropna=False)
            .size()
            .reset_index(name="count")
        )

        result = _to_records(grouped_data)

    else:
        raise ValueError(f"Unsupported structured operation: {operation}")

    return {
        "operation": operation.value,
        "authorized_rows": len(authorized_data),
        "filtered_rows": len(filtered_data),
        "result": result,
    }
