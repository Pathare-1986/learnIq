from fastapi import APIRouter, Depends, status

from src.controllers.ai_twin_controller import evaluate_twin_controller, ingest_quiz_result_controller
from src.models.ai_twin import (
    EvaluateTwinRequest,
    EvaluateTwinResponse,
    IngestTwinQuizResultRequest,
    IngestTwinQuizResultResponse,
)
from src.models.user import UserPublic
from src.middleware.jwt_bearer import get_current_user

router = APIRouter(prefix="/api/ai-twin", tags=["AI Twin"])


@router.post("/evaluate", response_model=EvaluateTwinResponse, status_code=status.HTTP_200_OK)
async def evaluate_twin(
    payload: EvaluateTwinRequest,
    current_user: UserPublic = Depends(get_current_user),
):
    return await evaluate_twin_controller(payload, current_user)


@router.post("/ingest-quiz-result", response_model=IngestTwinQuizResultResponse, status_code=status.HTTP_200_OK)
async def ingest_quiz_result(
    payload: IngestTwinQuizResultRequest,
    current_user: UserPublic = Depends(get_current_user),
):
    return await ingest_quiz_result_controller(payload, current_user)
