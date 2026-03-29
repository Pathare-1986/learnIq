from src.models.relearn import RelearnGenerateRequest, RelearnGenerateResponse
from src.services.relearn_service import generate_relearn_content


async def generate_relearn_controller(payload: RelearnGenerateRequest) -> RelearnGenerateResponse:
    return generate_relearn_content(payload)
