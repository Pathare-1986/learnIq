from src.models.study_timeline import TimelineDay, TimelineRequest
from src.services.study_timeline_service import generate_study_timeline


async def generate_timeline_controller(payload: TimelineRequest) -> list[TimelineDay]:
    return generate_study_timeline(payload)
