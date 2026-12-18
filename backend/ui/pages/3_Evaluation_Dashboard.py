
import json

import streamlit as st

from backend.ui.api_client import (
    APIError,
    evaluate_generated_response,
    generate_evaluation_report,
)
from backend.ui.auth_state import get_access_token, is_authenticated


def display_evaluation_result(result, answer=None):
    st.markdown("#### Evaluation Results")

    if answer is not None:
        st.markdown("**Generated Assistant Answer**")
        st.write(answer)
        st.divider()

    status = "PASS" if result["passed"] else "FAIL"
    st.markdown(f"**Result:** {status}")

    metrics = [
        ("Answer Relevance", "answer_relevance"),
        ("Faithfulness", "faithfulness"),
        ("Citation Correctness", "citation_correctness"),
        ("Retrieval Precision", "retrieval_precision"),
    ]

    columns = st.columns(4)

    for column, (label, key) in zip(columns, metrics):
        column.metric(label, f"{result[key] * 100:.1f}%")

    st.metric(
        "Response Latency",
        f"{result['latency_ms']:.2f} ms",
    )

    for reason in result.get("failure_reasons", []):
        st.warning(reason)


def render_evaluation_form(token):
    st.subheader("Evaluate an Assistant Response")

    with st.form("evaluation_form"):
        question = st.text_area(
            "Question",
            placeholder="Enter the question you want the assistant to answer.",
        )

        expected_answer = st.text_area(
            "Expected Answer",
            placeholder="Enter the reference answer for comparison.",
        )

        relevant_documents_text = st.text_input(
            "Relevant Document Filenames",
            placeholder="Example: leave_policy.pdf, employee_policy.docx",
            help="Enter the filenames that contain the expected information, separated by commas.",
        )

        submitted = st.form_submit_button(
            "Evaluate Response",
            type="primary",
        )

    if submitted:
        if not question.strip() or not expected_answer.strip():
            st.error("Question and expected answer are required.")
            return

        relevant_documents = [
            filename.strip()
            for filename in relevant_documents_text.split(",")
            if filename.strip()
        ]

        if not relevant_documents:
            st.error("Enter at least one relevant document filename.")
            return

        try:
            with st.spinner("Generating and evaluating the response..."):
                result = evaluate_generated_response(
                    question=question.strip(),
                    expected_answer=expected_answer.strip(),
                    relevant_documents=relevant_documents,
                    token=token,
                )

            evaluation = result["evaluation"]

            st.session_state.evaluation_results.append({
                "evaluation": evaluation,
                "answer": result["answer"],
            })

            st.session_state.pop("evaluation_report", None)

            st.success("Evaluation completed successfully.")

            display_evaluation_result(
                evaluation,
                result["answer"],
            )

        except APIError as error:
            st.error(f"Evaluation failed: {error}")


def render_evaluation_history():
    st.divider()
    st.subheader("Evaluation History")

    results = st.session_state.evaluation_results

    if not results:
        st.info("No evaluation results available yet.")
        return

    for index, item in enumerate(results, start=1):
        evaluation = item["evaluation"]

        with st.expander(
            f"Evaluation {index} — "
            f"{'PASS' if evaluation['passed'] else 'FAIL'}"
        ):
            display_evaluation_result(
                evaluation,
                item["answer"],
            )


def render_aggregate_report(token):
    st.divider()
    st.subheader("Aggregate Evaluation Report")

    results = st.session_state.evaluation_results

    if not results:
        st.info("Complete at least one evaluation to generate a report.")
        return

    if st.button("Generate Evaluation Report", type="primary"):
        try:
            evaluation_results = [
                item["evaluation"]
                for item in results
            ]

            with st.spinner("Generating aggregate report..."):
                report = generate_evaluation_report(
                    results=evaluation_results,
                    token=token,
                )

            st.session_state.evaluation_report = report

        except APIError as error:
            st.error(f"Report generation failed: {error}")

    report = st.session_state.get("evaluation_report")

    if report:
        st.markdown("#### Overall Results")

        columns = st.columns(3)

        columns[0].metric("Total Samples", report["total_samples"])
        columns[1].metric("Passed Samples", report["passed_samples"])
        columns[2].metric(
            "Pass Rate",
            f"{report['pass_rate'] * 100:.1f}%",
        )

        st.markdown("#### Average Metrics")

        metrics = [
            ("Answer Relevance", "average_answer_relevance"),
            ("Faithfulness", "average_faithfulness"),
            ("Citation Correctness", "average_citation_correctness"),
            ("Retrieval Precision", "average_retrieval_precision"),
        ]

        columns = st.columns(4)

        for column, (label, key) in zip(columns, metrics):
            column.metric(
                label,
                f"{report[key] * 100:.1f}%",
            )

        st.metric(
            "Average Latency",
            f"{report['average_latency_ms']:.2f} ms",
        )

        st.download_button(
            "Download Evaluation Report",
            data=json.dumps(report, indent=4),
            file_name="evaluation_report.json",
            mime="application/json",
        )


def render_evaluation_dashboard():
    st.title("Evaluation Dashboard")

    st.caption(
        "Evaluate generated answers using relevance, faithfulness, "
        "citation correctness and retrieval precision."
    )

    if not is_authenticated():
        st.warning("Please log in to access the evaluation dashboard.")
        st.stop()

    token = get_access_token()

    if "evaluation_results" not in st.session_state:
        st.session_state.evaluation_results = []

    render_evaluation_form(token)
    render_evaluation_history()
    render_aggregate_report(token)


render_evaluation_dashboard()

