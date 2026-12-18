
from fastapi import APIRouter, Body, Depends, HTTPException, status

from backend.api.dependencies import require_roles
from backend.schemas.evaluation import (
    EvaluationSample,
    EvaluationResult,
    EvaluationReport,
)
from backend.schemas.responses import ChatResponse
from backend.schemas.users import UserContext
from backend.services.chat_service import process_chat_query
from backend.services.evaluation_service import (
    evaluate_response,
    generate_evaluation_report,
)
from backend.retrieval.semantic_retriever import retrieve_relevant_chunks

router = APIRouter(
    prefix="/evaluation",
    tags=["Evaluation"],
)


@router.post("/evaluate-generated")
def evaluate_generated(
    sample: EvaluationSample,
    current_user: UserContext = Depends(require_roles("Admin")),
) -> dict:
    """Generate an assistant response and evaluate it automatically."""

    try:
        response = process_chat_query(
            query=sample.question,
            user=current_user,
        )

        retrieved_chunks = retrieve_relevant_chunks(
            query=sample.question,
            user=current_user,
            top_k=5,
        )

        result = evaluate_response(
            sample=sample,
            response=response,
            retrieved_chunks=retrieved_chunks,
        )

        return {
            "answer": response.answer,
            "evaluation": result.model_dump(),
        }

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during evaluation.",
        ) from error


@router.post("/evaluate", response_model=EvaluationResult)
def evaluate(
    sample: EvaluationSample,
    response: ChatResponse,
    retrieved_chunks: list[dict] = Body(...),
    current_user=Depends(require_roles("Admin")),
) -> EvaluationResult:
    """Evaluate an already generated RAG response."""

    try:
        return evaluate_response(
            sample=sample,
            response=response,
            retrieved_chunks=retrieved_chunks,
        )

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred during evaluation.",
        ) from error


@router.post("/report", response_model=EvaluationReport)
def create_report(
    results: list[EvaluationResult] = Body(...),
    current_user=Depends(require_roles("Admin")),
) -> EvaluationReport:
    """Generate an aggregate evaluation report."""

    try:
        return generate_evaluation_report(results)

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while generating the report.",
        ) from error
