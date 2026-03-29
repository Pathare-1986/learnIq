from fastapi import APIRouter, status

from src.controllers.root_cause_controller import predict_root_cause_controller
from src.models.root_cause import RootCausePredictRequest, RootCausePredictResponse

router = APIRouter(prefix="/api/root-cause", tags=["Root Cause"])


@router.post("/predict", response_model=RootCausePredictResponse, status_code=status.HTTP_200_OK)
async def predict_root_cause(payload: RootCausePredictRequest):
    return await predict_root_cause_controller(payload)
