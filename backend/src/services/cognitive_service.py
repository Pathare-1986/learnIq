import base64
from datetime import datetime, timezone
from typing import Optional

from src.core.exceptions import AppException
from src.db.mongo import MongoDB
from src.models.cognitive import CognitiveAnalyzeRequest


def _decode_image(image_data: str):
    try:
        payload = image_data.split(",", 1)[1] if "," in image_data else image_data
        image_bytes = base64.b64decode(payload)
    except Exception as exc:
        raise AppException(
            status_code=400,
            error="invalid_image",
            message="Invalid base64 image payload.",
        ) from exc

    try:
        import cv2
        import numpy as np
    except Exception:
        # If vision dependencies are not installed, keep endpoint available with fallback state.
        return None

    try:
        np_image = np.frombuffer(image_bytes, dtype=np.uint8)
        image = cv2.imdecode(np_image, cv2.IMREAD_COLOR)
        if image is None:
            return None
        return image
    except Exception as exc:
        raise AppException(
            status_code=422,
            error="image_decode_failed",
            message="Image payload received but could not be decoded.",
        ) from exc


def _calculate_ear(landmarks, eye_indexes: list[int]) -> float:
    import numpy as np

    eye = [landmarks.landmark[i] for i in eye_indexes]
    vertical_1 = np.linalg.norm(np.array([eye[1].x, eye[1].y]) - np.array([eye[5].x, eye[5].y]))
    vertical_2 = np.linalg.norm(np.array([eye[2].x, eye[2].y]) - np.array([eye[4].x, eye[4].y]))
    horizontal = np.linalg.norm(np.array([eye[0].x, eye[0].y]) - np.array([eye[3].x, eye[3].y]))
    return (vertical_1 + vertical_2) / max((2.0 * horizontal), 1e-6)


def _detect_face_presence(image) -> Optional[bool]:
    try:
        import cv2
    except Exception:
        return None

    try:
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        face_detector = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
        faces = face_detector.detectMultiScale(gray, scaleFactor=1.1, minNeighbors=4, minSize=(28, 28))
        return len(faces) > 0
    except Exception:
        return None


def _extract_emotion_scores(result: object) -> dict[str, float]:
    if not isinstance(result, dict):
        return {}

    raw_emotions = result.get("emotion")
    if not isinstance(raw_emotions, dict):
        return {}

    scores: dict[str, float] = {}
    for key, value in raw_emotions.items():
        try:
            scores[str(key).lower()] = float(value)
        except Exception:
            continue

    return scores


def _classify_from_emotion_scores(scores: dict[str, float], dominant_emotion: str) -> str:
    if not scores:
        # Fall back to dominant label logic if score distribution is unavailable.
        if dominant_emotion in {"angry", "sad", "fear", "disgust"}:
            return "confusion"
        return "focus"

    confusion_score = (
        scores.get("angry", 0.0)
        + scores.get("fear", 0.0)
        + scores.get("sad", 0.0)
        + scores.get("disgust", 0.0)
    )
    focus_score = scores.get("neutral", 0.0) + scores.get("happy", 0.0)
    surprise_score = scores.get("surprise", 0.0)

    # Mark confusion when negative emotional evidence is strong.
    if confusion_score >= 40.0 and confusion_score >= focus_score:
        return "confusion"

    # Surprise often accompanies uncertainty during test solving.
    if surprise_score >= 35.0 and focus_score < 55.0:
        return "confusion"

    if dominant_emotion in {"angry", "sad", "fear", "disgust"}:
        return "confusion"

    return "focus"


def detect_cognitive_state(image: Optional[object]) -> tuple[str, bool, int]:
    if image is None:
        # Keep test flow usable when image decoding or vision dependencies are unavailable.
        return "focus", True, 1

    face_present_opencv = _detect_face_presence(image)
    face_present_mediapipe: Optional[bool] = None

    cognitive_state = "focus"
    face_detected = False

    try:
        import cv2
        from mediapipe import solutions

        face_mesh = solutions.face_mesh.FaceMesh(static_image_mode=True, max_num_faces=1)
        mesh_result = face_mesh.process(cv2.cvtColor(image, cv2.COLOR_BGR2RGB))

        if mesh_result.multi_face_landmarks:
            face_present_mediapipe = True
            face_detected = True
            landmarks = mesh_result.multi_face_landmarks[0]

            left_ear = _calculate_ear(landmarks, [33, 159, 158, 133, 153, 144])
            right_ear = _calculate_ear(landmarks, [362, 385, 387, 263, 373, 380])
            ear = (left_ear + right_ear) / 2.0

            if ear < 0.20:
                return "fatigue", True, 1
        else:
            face_present_mediapipe = False
    except Exception as exc:
        print(f"[CognitiveService] MediaPipe analysis failed: {exc}")

    if face_present_opencv is True or face_present_mediapipe is True:
        face_detected = True

    if face_present_opencv is False and face_present_mediapipe is False:
        return "away", False, 0

    if face_present_opencv is None and face_present_mediapipe is None:
        # If no detector can run, avoid false away alerts.
        return "focus", True, 1

    try:
        from deepface import DeepFace

        analysis = DeepFace.analyze(
            image,
            actions=["emotion"],
            enforce_detection=False,
            detector_backend="opencv",
            silent=True,
        )
        result = analysis[0] if isinstance(analysis, list) else analysis
        dominant_emotion = str(result.get("dominant_emotion", "neutral")).lower() if isinstance(result, dict) else "neutral"
        scores = _extract_emotion_scores(result)
        cognitive_state = _classify_from_emotion_scores(scores, dominant_emotion)

        print(
            "[CognitiveService] DeepFace classification",
            {
                "dominant_emotion": dominant_emotion,
                "focus_score": round(scores.get("neutral", 0.0) + scores.get("happy", 0.0), 2),
                "confusion_score": round(
                    scores.get("angry", 0.0)
                    + scores.get("fear", 0.0)
                    + scores.get("sad", 0.0)
                    + scores.get("disgust", 0.0),
                    2,
                ),
                "surprise_score": round(scores.get("surprise", 0.0), 2),
                "state": cognitive_state,
            },
        )
    except Exception as exc:
        print(f"[CognitiveService] DeepFace analysis failed: {exc}")

    return cognitive_state, face_detected, 1


async def analyze_and_store_state(payload: CognitiveAnalyzeRequest) -> tuple[str, bool, int]:
    image = _decode_image(payload.image)
    cognitive_state, face_detected, face_presence_value = detect_cognitive_state(image)

    log_entry = {
        "created_at": datetime.now(tz=timezone.utc),
        "session_id": payload.session_id,
        "elapsed_seconds": payload.elapsed_seconds,
        "cognitive_state": cognitive_state,
        "face_detected": face_detected,
        "face_presence_value": face_presence_value,
    }

    try:
        await MongoDB.cognitive_logs_collection().insert_one(log_entry)
    except Exception:
        # Tracking should not fail the quiz flow if logging storage is temporarily unavailable.
        pass

    return cognitive_state, face_detected, face_presence_value
