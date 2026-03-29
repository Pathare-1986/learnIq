from fastapi import APIRouter, status

from src.controllers.cognitive_controller import analyze_state_controller
from src.models.cognitive import CognitiveAnalyzeRequest, CognitiveAnalyzeResponse

router = APIRouter(prefix="/api/cognitive", tags=["Cognitive Tracking"])


@router.post("/analyze-state", response_model=CognitiveAnalyzeResponse, status_code=status.HTTP_200_OK)
async def analyze_state(payload: CognitiveAnalyzeRequest):
    return await analyze_state_controller(payload)
