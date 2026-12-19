import os
from typing import Any

import httpx
import streamlit as st


def get_api_base_url() -> str:
    """Get the backend URL from environment variables or Streamlit secrets."""

    api_url = os.getenv("API_BASE_URL")

    if not api_url:
        try:
            api_url = st.secrets.get("API_BASE_URL")
        except Exception:
            api_url = None

    return (api_url or "http://127.0.0.1:8000").rstrip("/")


API_BASE_URL = get_api_base_url()

DEFAULT_TIMEOUT = 30.0
CHAT_TIMEOUT = 120.0


class APIError(Exception):
    """Raised when the backend API returns an unsuccessful response."""


def _handle_response(response: httpx.Response) -> Any:
    """Validate an HTTP response and return its JSON content."""

    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as error:
        try:
            error_data = response.json()
            detail = error_data.get("detail", response.text)
        except ValueError:
            detail = response.text or "Unknown API error."

        raise APIError(
            f"API request failed ({response.status_code}): {detail}"
        ) from error

    try:
        return response.json()
    except ValueError as error:
        raise APIError("The backend returned an invalid JSON response.") from error


def _request(
    method: str,
    endpoint: str,
    token: str | None = None,
    timeout: float = DEFAULT_TIMEOUT,
    **kwargs,
) -> Any:
    """Send an HTTP request to the FastAPI backend."""

    headers = kwargs.pop("headers", {})

    if token:
        headers["Authorization"] = f"Bearer {token}"

    try:
        response = httpx.request(
            method=method,
            url=f"{API_BASE_URL}{endpoint}",
            headers=headers,
            timeout=timeout,
            **kwargs,
        )

    except httpx.TimeoutException as error:
        raise APIError("The request timed out. Please try again.") from error

    except httpx.RequestError as error:
        raise APIError(
            "Unable to connect to the backend. "
            "Please ensure the FastAPI server is running."
        ) from error

    return _handle_response(response)


# --------------------------------------------------
# Authentication
# --------------------------------------------------


def login(username: str, password: str) -> dict:
    """Authenticate a user and return the JWT token."""

    return _request(
        "POST",
        "/auth/login",
        json={
            "username": username,
            "password": password,
        },
    )


# --------------------------------------------------
# Chat
# --------------------------------------------------


def ask_question(
    query: str,
    token: str,
) -> dict:
    """Submit a question to the RAG-powered assistant."""

    return _request(
        "POST",
        "/chat/ask",
        token=token,
        json={"query": query},
        timeout=CHAT_TIMEOUT,
    )


# --------------------------------------------------
# Document management
# --------------------------------------------------


def upload_document(
    file_name: str,
    file_bytes: bytes,
    department: str,
    allowed_roles: list[str],
    token: str,
    content_type: str = "application/octet-stream",
) -> dict:
    """Upload a document for ingestion."""

    return _request(
        "POST",
        "/documents/upload",
        token=token,
        files={
            "file": (
                file_name,
                file_bytes,
                content_type,
            )
        },
        data={
            "department": department,
            "allowed_roles": ",".join(allowed_roles),
        },
    )


def delete_document(
    document_id: str,
    token: str,
) -> dict:
    """Delete an uploaded document."""

    return _request(
        "DELETE",
        f"/documents/{document_id}",
        token=token,
    )


def get_uploaded_documents(token: str) -> list[dict]:
    """Retrieve the persistent document list from the backend."""

    return _request(
        "GET",
        "/documents/",
        token=token,
    )


# --------------------------------------------------
# Evaluation
# --------------------------------------------------


def evaluate_generated_response(
    question: str,
    expected_answer: str,
    relevant_documents: list[str],
    token: str,
) -> dict:
    """Generate and evaluate an assistant response automatically."""

    return _request(
        "POST",
        "/evaluation/evaluate-generated",
        token=token,
        json={
            "question": question,
            "expected_answer": expected_answer,
            "relevant_documents": relevant_documents,
        },
        timeout=CHAT_TIMEOUT,
    )


def evaluate_response(
    sample: dict,
    response: dict,
    retrieved_chunks: list[dict],
    token: str,
) -> dict:
    """Evaluate one generated assistant response."""

    return _request(
        "POST",
        "/evaluation/evaluate",
        token=token,
        json={
            "sample": sample,
            "response": response,
            "retrieved_chunks": retrieved_chunks,
        },
    )


def generate_evaluation_report(
    results: list[dict],
    token: str,
) -> dict:
    """Generate an aggregate evaluation report."""

    return _request(
        "POST",
        "/evaluation/report",
        token=token,
        json=results,
    )


# --------------------------------------------------
# System monitoring
# --------------------------------------------------


def get_application_health() -> dict:
    """Retrieve basic application health information."""

    return _request(
        "GET",
        "/monitoring/health",
    )


def get_vector_database_health() -> dict:
    """Retrieve vector database health information."""

    return _request(
        "GET",
        "/monitoring/health/vector-db",
    )


def get_system_monitoring(token: str) -> dict:
    """Retrieve detailed system information (Admin only)."""

    return _request(
        "GET",
        "/monitoring/system",
        token=token,
    )
