from pathlib import Path

import joblib

MODEL_PATH = Path(__file__).resolve().parent / "root_cause_model.pkl"


def _apply_model_compatibility_patch(model):
    estimators = getattr(model, "estimators_", None)
    if not estimators:
        return
    for estimator in estimators:
        if not hasattr(estimator, "monotonic_cst"):
            setattr(estimator, "monotonic_cst", None)


def predict_root_cause(scores_dict):
    """
    Predict the root cause based on the given scores.

    Args:
        scores_dict (dict): A dictionary with keys 'Algebra', 'Functions', 'Limits', 'Differentiation', 'Integration'
                            and their corresponding integer scores (0-100).

    Returns:
        str: Predicted root cause.
    """
    model = joblib.load(MODEL_PATH)
    _apply_model_compatibility_patch(model)

    input_data = [[
        scores_dict["Algebra"],
        scores_dict["Functions"],
        scores_dict["Limits"],
        scores_dict["Differentiation"],
        scores_dict["Integration"],
    ]]

    try:
        prediction = model.predict(input_data)
    except AttributeError:
        _apply_model_compatibility_patch(model)
        prediction = model.predict(input_data)

    return prediction[0]


if __name__ == "__main__":
    sample_scores = {
        "Algebra": 85,
        "Functions": 90,
        "Limits": 75,
        "Differentiation": 80,
        "Integration": 70,
    }
    result = predict_root_cause(sample_scores)
    print(f"Predicted Root Cause: {result}")
