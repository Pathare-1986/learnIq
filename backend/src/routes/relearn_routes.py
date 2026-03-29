from fastapi import APIRouter, status

from src.controllers.relearn_controller import generate_relearn_controller
from src.models.relearn import RelearnGenerateRequest, RelearnGenerateResponse

router = APIRouter(prefix="/api/relearn", tags=["Relearn"])


@router.post("/generate", response_model=RelearnGenerateResponse, status_code=status.HTTP_200_OK)
async def generate_relearn(payload: RelearnGenerateRequest):
    return await generate_relearn_controller(payload)
