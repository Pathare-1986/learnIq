from datetime import datetime, timezone
from pathlib import Path

from src.models.root_cause import RootCausePredictRequest
from src.db.mongo import MongoDB
from src.core.exceptions import AppException
from predict import predict_root_cause as predict_root_cause_model


def _model_path() -> Path:
    return Path(__file__).resolve().parents[2] / "root_cause_model.pkl"


def predict_root_cause(scores: RootCausePredictRequest) -> str:
    try:
        prediction = predict_root_cause_model(
            {
                "Algebra": scores.Algebra,
                "Functions": scores.Functions,
                "Limits": scores.Limits,
                "Differentiation": scores.Differentiation,
                "Integration": scores.Integration,
            }
        )
        return str(prediction)
    except Exception as exc:
        raise AppException(
            status_code=500,
            error="prediction_failed",
            message="Model prediction failed for provided input scores.",
        ) from exc


async def predict_and_store_root_cause(scores: RootCausePredictRequest) -> str:
    predicted = predict_root_cause(scores)

    payload = {
        "scores": {
            "Algebra": scores.Algebra,
            "Functions": scores.Functions,
            "Limits": scores.Limits,
            "Differentiation": scores.Differentiation,
            "Integration": scores.Integration,
        },
        "predicted_root_cause": predicted,
        "predictedRootCause": predicted,
        "created_at": datetime.now(tz=timezone.utc),
        "model_path": str(_model_path()),
    }

    try:
        await MongoDB.root_cause_predictions_collection().insert_one(payload)
    except Exception as exc:
        raise AppException(
            status_code=500,
            error="db_save_failed",
            message="Prediction generated but failed to save in database.",
        ) from exc

    return predicted
