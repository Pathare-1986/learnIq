from src.models.interaction import (
    InteractionSessionIngestRequest,
    InteractionSessionIngestResponse,
    InteractionSummaryResponse,
)
from src.services.interaction_service import get_interaction_summary, ingest_interaction_session


async def ingest_interaction_session_controller(
    payload: InteractionSessionIngestRequest,
) -> InteractionSessionIngestResponse:
    event_count = await ingest_interaction_session(payload)
    return InteractionSessionIngestResponse(
        accepted=True,
        session_id=payload.session_id,
        event_count=event_count,
    )


async def get_interaction_summary_controller(session_id: str, consume: bool) -> InteractionSummaryResponse:
    return await get_interaction_summary(session_id=session_id, consume=consume)
