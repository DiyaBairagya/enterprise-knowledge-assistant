import json
import streamlit as st

from backend.ui.api_client import (
    APIError,
    evaluate_response,
    generate_evaluation_report,
)
from backend.ui.auth_state import get_access_token


def initialize_evaluation_state():
    """Initialize evaluation results in session state."""

    if "evaluation_results" not in st.session_state:
        st.session_state["evaluation_results"] = []


def render_evaluation_form():
    """Evaluate a complete RAG response with its actual sources."""

    st.subheader("Evaluate an Individual RAG Response")

    st.info(
        "Provide the complete assistant response and the actual "
        "retrieved chunks used to generate it."
    )

    with st.form("evaluation_form"):

        sample_id = st.text_input("Sample ID")
        question = st.text_area("Evaluation Question")
        expected_answer = st.text_area("Expected Answer")

        relevant_documents = st.text_input(
            "Relevant Document Names",
            placeholder="policy.pdf, handbook.docx",
        )

        response_json = st.text_area(
            "Complete ChatResponse JSON",
            height=220,
            placeholder='''{
  "answer": "Employees must submit leave requests to their managers.",
  "citations": [
    {
      "source_filename": "leave_policy.pdf",
      "file_type": "pdf",
      "page_number": 2,
      "section_heading": "Leave Approval",
      "excerpt": "Employees must submit leave requests..."
    }
  ],
  "is_answerable": true,
  "query_type": "semantic",
  "retrieved_chunks": 3,
  "latency_ms": 450.0
}''',
        )

        chunks_json = st.text_area(
            "Retrieved Chunks JSON",
            height=220,
            placeholder='''[
  {
    "text": "Employees must submit leave requests...",
    "metadata": {
      "source_filename": "leave_policy.pdf"
    }
  }
]''',
        )

        submitted = st.form_submit_button(
            "Evaluate Response",
            type="primary",
            use_container_width=True,
        )

    if not submitted:
        return

    if not all([
        sample_id.strip(),
        question.strip(),
        expected_answer.strip(),
        response_json.strip(),
        chunks_json.strip(),
    ]):
        st.error("Please complete all required fields.")
        return

    try:
        response = json.loads(response_json)
        retrieved_chunks = json.loads(chunks_json)

    except json.JSONDecodeError as error:
        st.error(f"Invalid JSON: {error}")
        return

    if not isinstance(response, dict):
        st.error("ChatResponse must be a JSON object.")
        return

    if not isinstance(retrieved_chunks, list):
        st.error("Retrieved chunks must be a JSON array.")
        return

    required_fields = {
        "answer",
        "citations",
        "is_answerable",
        "query_type",
        "retrieved_chunks",
        "latency_ms",
    }

    missing_fields = required_fields - response.keys()

    if missing_fields:
        st.error(
            f"ChatResponse is missing fields: {', '.join(sorted(missing_fields))}"
        )
        return

    if not isinstance(response["citations"], list):
        st.error("The citations field must be a JSON array.")
        return

    if not all(isinstance(chunk, dict) for chunk in retrieved_chunks):
        st.error("Every retrieved chunk must be a JSON object.")
        return

    if not all(
        isinstance(chunk.get("text"), str)
        and isinstance(chunk.get("metadata"), dict)
        for chunk in retrieved_chunks
    ):
        st.error(
            "Each retrieved chunk must contain text and metadata fields."
        )
        return

    sample = {
        "sample_id": sample_id.strip(),
        "question": question.strip(),
        "expected_answer": expected_answer.strip(),
        "relevant_documents": [
            name.strip()
            for name in relevant_documents.split(",")
            if name.strip()
        ],
    }

    token = get_access_token()

    try:
        with st.spinner("Evaluating RAG response..."):
            result = evaluate_response(
                sample=sample,
                response=response,
                retrieved_chunks=retrieved_chunks,
                token=token,
            )

        st.session_state["evaluation_results"].append(result)

        st.success("Evaluation completed successfully.")

        display_evaluation_result(result)

    except APIError as error:
        st.error(f"Evaluation failed: {error}")


def display_evaluation_result(result):
    """Display metrics for one evaluation result."""

    st.subheader("Evaluation Result")

    metric_columns = st.columns(4)

    metrics = [
        ("Answer Relevance", "answer_relevance"),
        ("Faithfulness", "faithfulness"),
        ("Citation Correctness", "citation_correctness"),
        ("Retrieval Precision", "retrieval_precision"),
    ]

    for column, (label, key) in zip(metric_columns, metrics):
        value = result.get(key)

        with column:
            if value is not None:
                st.metric(label, f"{value:.2f}")
            else:
                st.metric(label, "N/A")

    st.metric(
        "Latency",
        f"{result.get('latency_ms', 0):.2f} ms",
    )

    if result.get("passed"):
        st.success("Evaluation passed.")
    else:
        st.error("Evaluation failed.")

    failure_reasons = result.get("failure_reasons", [])

    if failure_reasons:
        st.markdown("**Failure Reasons**")

        for reason in failure_reasons:
            st.write(f"- {reason}")


def render_evaluation_history():
    """Display all evaluation results from this session."""

    results = st.session_state["evaluation_results"]

    st.subheader("Evaluation History")

    if not results:
        st.info("No evaluations have been performed in this session.")
        return

    for index, result in enumerate(results, start=1):
        with st.expander(
            f"Evaluation {index} — "
            f"{'Passed' if result.get('passed') else 'Failed'}"
        ):
            display_evaluation_result(result)


def render_evaluation_report():
    """Generate an aggregate report from completed evaluations."""

    st.subheader("Aggregate Evaluation Report")

    results = st.session_state["evaluation_results"]

    if not results:
        st.info("Complete at least one evaluation to generate a report.")
        return

    if st.button(
        "Generate Evaluation Report",
        type="primary",
    ):
        token = get_access_token()

        try:
            with st.spinner("Generating evaluation report..."):
                report = generate_evaluation_report(
                    results=results,
                    token=token,
                )

            st.success("Evaluation report generated.")

            st.metric("Total Samples", report.get("total_samples", 0))
            st.metric("Passed Samples", report.get("passed_samples", 0))
            st.metric(
                "Pass Rate",
                f"{report.get('pass_rate', 0):.2%}",
            )

            st.divider()

            report_metrics = [
                ("Average Answer Relevance", "average_answer_relevance"),
                ("Average Faithfulness", "average_faithfulness"),
                ("Average Citation Correctness", "average_citation_correctness"),
                ("Average Retrieval Precision", "average_retrieval_precision"),
            ]

            columns = st.columns(4)

            for column, (label, key) in zip(columns, report_metrics):
                value = report.get(key)

                with column:
                    if value is not None:
                        st.metric(label, f"{value:.2f}")
                    else:
                        st.metric(label, "N/A")

            st.metric(
                "Average Latency",
                f"{report.get('average_latency_ms', 0):.2f} ms",
            )

            st.json(report)

        except APIError as error:
            st.error(f"Report generation failed: {error}")


def render_evaluation_dashboard():
    """Render the evaluation dashboard."""

    st.title("RAG Evaluation Dashboard")

    st.write(
        "Evaluate generated responses and monitor retrieval "
        "and answer quality using evaluation metrics."
    )

    initialize_evaluation_state()

    render_evaluation_form()

    st.divider()

    render_evaluation_history()

    st.divider()

    render_evaluation_report()


render_evaluation_dashboard()
