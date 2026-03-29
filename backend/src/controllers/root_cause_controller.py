from src.models.root_cause import RootCausePredictRequest, RootCausePredictResponse
from src.services.root_cause_service import predict_and_store_root_cause


async def predict_root_cause_controller(payload: RootCausePredictRequest) -> RootCausePredictResponse:
    predicted = await predict_and_store_root_cause(payload)
    return RootCausePredictResponse(predicted_root_cause=predicted)
