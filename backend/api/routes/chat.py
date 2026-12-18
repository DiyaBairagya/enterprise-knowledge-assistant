from fastapi import APIRouter, Depends, HTTPException, status

from backend.api.dependencies import get_current_user
from backend.schemas.queries import QueryRequest
from backend.schemas.responses import ChatResponse
from backend.schemas.users import UserContext
from backend.services.chat_service import process_chat_query

router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)


@router.post("/ask", response_model=ChatResponse)
def ask_question(
    request: QueryRequest,
    current_user: UserContext = Depends(get_current_user),
) -> ChatResponse:
    """Process an authenticated user's question through the RAG pipeline."""

    try:
        response = process_chat_query(
            query=request.query,
            user=current_user,
        )
        return response

    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while processing your question.",
        ) from error