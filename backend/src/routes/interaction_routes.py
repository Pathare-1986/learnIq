from fastapi import APIRouter, Query, status

from src.controllers.interaction_controller import (
    get_interaction_summary_controller,
    ingest_interaction_session_controller,
)
from src.models.interaction import (
    InteractionSessionIngestRequest,
    InteractionSessionIngestResponse,
    InteractionSummaryResponse,
)

router = APIRouter(prefix="/api/interactions", tags=["Interaction Tracking"])


@router.post("/sessions/ingest", response_model=InteractionSessionIngestResponse, status_code=status.HTTP_200_OK)
async def ingest_interaction_session(payload: InteractionSessionIngestRequest):
    return await ingest_interaction_session_controller(payload)


@router.get(
    "/sessions/{session_id}/summary",
    response_model=InteractionSummaryResponse,
    status_code=status.HTTP_200_OK,
)
async def get_interaction_summary(session_id: str, consume: bool = Query(default=True)):
    return await get_interaction_summary_controller(session_id=session_id, consume=consume)
