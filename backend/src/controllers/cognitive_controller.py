from src.models.cognitive import CognitiveAnalyzeRequest, CognitiveAnalyzeResponse
from src.services.cognitive_service import analyze_and_store_state


async def analyze_state_controller(payload: CognitiveAnalyzeRequest) -> CognitiveAnalyzeResponse:
    cognitive_state, face_detected, face_presence_value = await analyze_and_store_state(payload)
    return CognitiveAnalyzeResponse(
        cognitive_state=cognitive_state,
        face_detected=face_detected,
        face_presence_value=face_presence_value,
        elapsed_seconds=payload.elapsed_seconds,
    )
