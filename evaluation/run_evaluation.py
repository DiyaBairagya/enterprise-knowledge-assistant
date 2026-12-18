
import argparse
import asyncio
import json
from pathlib import Path

from backend.schemas.evaluation import EvaluationSample
from backend.schemas.users import UserContext
from backend.retrieval.semantic_retriever import retrieve_relevant_chunks
from backend.rag.rag_pipeline import run_rag_pipeline
from backend.services.evaluation_service import (
    evaluate_response,
    generate_evaluation_report,
)
from backend.services.ragas_evaluator import evaluate_with_ragas


ROOT_DIR = Path(__file__).resolve().parent.parent
DATASET_PATH = ROOT_DIR / "evaluation" / "evaluation_dataset.json"
REPORT_DIR = ROOT_DIR / "evaluation" / "evaluation_report"

TEST_USER = UserContext(
    user_id="demo-hr-001",
    name="HR Demo User",
    role="HR",
    department="Human Resources",
)

TOP_K = 5

RAGAS_METRICS = [
    "faithfulness",
    "answer_relevancy",
    "context_precision",
    "context_recall",
]


def load_dataset() -> list[EvaluationSample]:
    """Load and validate evaluation samples."""

    with DATASET_PATH.open("r", encoding="utf-8") as file:
        raw_samples = json.load(file)

    return [
        EvaluationSample.model_validate(sample)
        for sample in raw_samples
    ]


async def run_ragas_evaluation(
    sample: EvaluationSample,
    answer: str,
    retrieved_chunks: list[dict],
) -> dict:
    """Run RAGAS metrics for one answerable sample."""

    contexts = [
        chunk["text"]
        for chunk in retrieved_chunks
        if chunk.get("text")
    ]

    if not contexts:
        raise ValueError("No retrieved contexts available for RAGAS.")

    return await evaluate_with_ragas(
        question=sample.question,
        answer=answer,
        reference=sample.expected_answer,
        retrieved_contexts=contexts,
    )


def build_ragas_summary(ragas_results: list[dict]) -> dict:
    """Calculate aggregate RAGAS scores."""

    successful_scores = [
        item["scores"]
        for item in ragas_results
        if item["scores"] is not None
    ]

    return {
        "evaluated_samples": len(ragas_results),
        "successful_samples": len(successful_scores),
        "failed_samples": len(ragas_results) - len(successful_scores),
        "average_scores": {
            metric: round(
                sum(scores[metric] for scores in successful_scores)
                / len(successful_scores),
                4,
            )
            if successful_scores else None
            for metric in RAGAS_METRICS
        },
        "individual_results": ragas_results,
    }


def run_evaluation(
    use_ragas: bool = False,
    limit: int | None = None,
):
    """Run custom evaluation and optionally RAGAS evaluation."""

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    samples = load_dataset()

    if not samples:
        raise ValueError("Evaluation dataset is empty.")

    if limit is not None:
        if limit < 1:
            raise ValueError("Evaluation limit must be at least 1.")
        samples = samples[:limit]

    evaluation_results = []
    custom_result_objects = []
    unsupported_checks = []
    ragas_results = []

    print(f"\nStarting evaluation of {len(samples)} samples.")
    print(f"RAGAS enabled: {use_ragas}\n")

    for index, sample in enumerate(samples, start=1):
        print(
            f"[{index}/{len(samples)}] "
            f"Evaluating {sample.sample_id}: {sample.question}"
        )

        retrieved_chunks = retrieve_relevant_chunks(
            query=sample.question,
            user=TEST_USER,
            top_k=TOP_K,
        )

        response = run_rag_pipeline(
            query=sample.question,
            user=TEST_USER,
            top_k=TOP_K,
        )

        if not sample.relevant_documents:
            passed = not response.is_answerable

            unsupported_checks.append({
                "sample_id": sample.sample_id,
                "question": sample.question,
                "generated_answer": response.answer,
                "is_answerable": response.is_answerable,
                "passed": passed,
            })

            print(
                "  Unsupported-question check:",
                "PASSED" if passed else "FAILED",
            )
            continue

        result = evaluate_response(
            sample=sample,
            response=response,
            retrieved_chunks=retrieved_chunks,
        )
        custom_result_objects.append(result)

        result_data = result.model_dump(mode="json")

        print(
            f"  Custom evaluation: "
            f"{'PASSED' if result.passed else 'FAILED'}"
        )
        print(
            f"  Relevance: {result.answer_relevance:.2f} | "
            f"Faithfulness: {result.faithfulness:.2f} | "
            f"Citations: {result.citation_correctness:.2f} | "
            f"Retrieval: {result.retrieval_precision:.2f}"
        )

        if use_ragas:
            try:
                scores = asyncio.run(
                    run_ragas_evaluation(
                        sample=sample,
                        answer=response.answer,
                        retrieved_chunks=retrieved_chunks,
                    )
                )

                ragas_results.append({
                    "sample_id": sample.sample_id,
                    "scores": scores,
                    "error": None,
                })

                result_data["ragas_scores"] = scores
                result_data["ragas_error"] = None

                print(
                    "  RAGAS: "
                    + " | ".join(
                        f"{name}: {score:.2f}"
                        for name, score in scores.items()
                    )
                )

            except Exception as exc:
                error_message = (
                    f"{type(exc).__name__}: {exc}"
                )

                ragas_results.append({
                    "sample_id": sample.sample_id,
                    "scores": None,
                    "error": error_message,
                })

                result_data["ragas_scores"] = None
                result_data["ragas_error"] = error_message

                print(f"  RAGAS evaluation failed: {error_message}")

        evaluation_results.append(result_data)

    if not evaluation_results:
        raise ValueError("No answerable samples were evaluated.")

    # Generate the existing custom aggregate report.
    report = generate_evaluation_report(custom_result_objects)

    # Recreate the Pydantic results from their original evaluation objects.
    # The original objects are retained separately for report generation.
    # This list is populated from the custom evaluation results below.

    ragas_summary = (
        build_ragas_summary(ragas_results)
        if use_ragas else None
    )

    results_data = {
        "individual_results": evaluation_results,
        "unsupported_question_checks": unsupported_checks,
    }

    report_data = report.model_dump(mode="json")

    if use_ragas:
        results_data["ragas_summary"] = ragas_summary
        report_data["ragas_summary"] = ragas_summary

        with (REPORT_DIR / "ragas_report.json").open(
            "w", encoding="utf-8"
        ) as file:
            json.dump(ragas_summary, file, indent=4)

    with (REPORT_DIR / "results.json").open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(results_data, file, indent=4)

    with (REPORT_DIR / "report.json").open(
        "w", encoding="utf-8"
    ) as file:
        json.dump(report_data, file, indent=4)

    print("\n========== EVALUATION SUMMARY ==========")
    print(f"Answerable samples evaluated: {report.total_samples}")
    print(f"Passed samples: {report.passed_samples}")
    print(f"Pass rate: {report.pass_rate:.2%}")
    print(f"Average answer relevance: {report.average_answer_relevance:.2f}")
    print(f"Average faithfulness: {report.average_faithfulness:.2f}")
    print(f"Average citation correctness: {report.average_citation_correctness:.2f}")
    print(f"Average retrieval precision: {report.average_retrieval_precision:.2f}")
    print(f"Average latency: {report.average_latency_ms:.2f} ms")

    if unsupported_checks:
        passed = sum(
            check["passed"] for check in unsupported_checks
        )
        print(
            f"Unsupported-question checks: "
            f"{passed}/{len(unsupported_checks)} passed"
        )

    if use_ragas:
        print("\n========== RAGAS SUMMARY ==========")
        print(
            f"Successful RAGAS samples: "
            f"{ragas_summary['successful_samples']}/"
            f"{ragas_summary['evaluated_samples']}"
        )

        for metric, score in ragas_summary["average_scores"].items():
            print(
                f"Average {metric}: "
                f"{score if score is not None else 'N/A'}"
            )

    print(f"\nReports saved in: {REPORT_DIR}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Evaluate the Enterprise Knowledge Assistant."
    )

    parser.add_argument(
        "--ragas",
        action="store_true",
        help="Enable RAGAS evaluation.",
    )

    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Evaluate only the first N dataset samples.",
    )

    args = parser.parse_args()

    run_evaluation(
        use_ragas=args.ragas,
        limit=args.limit,
    )
