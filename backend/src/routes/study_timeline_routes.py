from fastapi import APIRouter, status

from src.controllers.study_timeline_controller import generate_timeline_controller
from src.models.study_timeline import TimelineDay, TimelineRequest

router = APIRouter(prefix="/api/study-timeline", tags=["Study Timeline"])


@router.post("/generate", response_model=list[TimelineDay], status_code=status.HTTP_200_OK)
async def generate_timeline(payload: TimelineRequest):
    return await generate_timeline_controller(payload)
