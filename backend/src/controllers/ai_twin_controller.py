from src.models.user import UserPublic
from src.models.ai_twin import EvaluateTwinRequest, EvaluateTwinResponse, IngestTwinQuizResultRequest, IngestTwinQuizResultResponse
from src.services.ai_twin_service import evaluate_twin, ingest_quiz_result


async def evaluate_twin_controller(payload: EvaluateTwinRequest, current_user: UserPublic) -> EvaluateTwinResponse:
    return await evaluate_twin(payload, student_id=current_user.id)


async def ingest_quiz_result_controller(
    payload: IngestTwinQuizResultRequest,
    current_user: UserPublic,
) -> IngestTwinQuizResultResponse:
    return await ingest_quiz_result(payload, student_id=current_user.id)
