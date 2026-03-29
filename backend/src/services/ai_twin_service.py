from datetime import datetime, timezone
from typing import Any

from src.core.exceptions import AppException
from src.db.mongo import MongoDB
from src.models.ai_twin import EvaluateTwinRequest, EvaluateTwinResponse, IngestTwinQuizResultRequest, IngestTwinQuizResultResponse
from src.services.ai_twin_engine import TwinSignalInput, evaluate_twin_risk


DEFAULT_STUDENT_ID = "student_1"
DEFAULT_WEAK_TOPICS = ["Algebra", "Functions", "Integration"]
ACTIVE_MATH_TOPICS = {"Algebra", "Functions", "Limits", "Differentiation", "Integration"}
MAX_HISTORY_RECORDS = 15


async def ensure_default_twin_profile() -> None:
    existing = await MongoDB.ai_twin_profiles_collection().find_one({"student_id": DEFAULT_STUDENT_ID})
    if existing:
        return

    now = datetime.now(tz=timezone.utc)
    await MongoDB.ai_twin_profiles_collection().insert_one(
        {
            "student_id": DEFAULT_STUDENT_ID,
            "avg_focus_span_minutes": 25,
            "avg_time_per_question": 32,
            "fatigue_trigger_topics": DEFAULT_WEAK_TOPICS,
            "avg_guess_time": 8,
            "created_at": now,
            "updated_at": now,
        }
    )


async def ensure_twin_profile_for_student(student_id: str) -> None:
    existing = await MongoDB.ai_twin_profiles_collection().find_one({"student_id": student_id})
    if existing:
        return

    now = datetime.now(tz=timezone.utc)
    await MongoDB.ai_twin_profiles_collection().insert_one(
        {
            "student_id": student_id,
            "avg_focus_span_minutes": 25,
            "avg_time_per_question": 32,
            "fatigue_trigger_topics": DEFAULT_WEAK_TOPICS,
            "avg_guess_time": 8,
            "created_at": now,
            "updated_at": now,
        }
    )


def _derive_weak_topics_from_history(history_records: list[dict[str, Any]]) -> list[str]:
    by_topic: dict[str, dict[str, float]] = {}

    for record in history_records:
        topic_items = record.get("topic_performance")
        if not isinstance(topic_items, list):
            continue

        for item in topic_items:
            if not isinstance(item, dict):
                continue

            topic = str(item.get("topic") or "")
            if topic not in ACTIVE_MATH_TOPICS:
                continue

            correct = item.get("correct")
            total = item.get("total")
            if not isinstance(correct, int) or not isinstance(total, int) or total <= 0:
                continue

            bucket = by_topic.setdefault(topic, {"correct": 0.0, "total": 0.0})
            bucket["correct"] += float(correct)
            bucket["total"] += float(total)

    if not by_topic:
        return DEFAULT_WEAK_TOPICS.copy()

    candidates: list[tuple[str, float, float]] = []
    for topic, stats in by_topic.items():
        total = stats["total"]
        if total <= 0:
            continue
        accuracy = (stats["correct"] / total) * 100.0
        candidates.append((topic, accuracy, total))

    if not candidates:
        return DEFAULT_WEAK_TOPICS.copy()

    weak_topics = [topic for topic, accuracy, total in candidates if total >= 2 and accuracy < 65.0]
    if weak_topics:
        weak_topics.sort(key=lambda topic: next(acc for t, acc, _ in candidates if t == topic))
        return weak_topics[:3]

    fallback = sorted(candidates, key=lambda row: row[1])
    return [row[0] for row in fallback[: min(3, len(fallback))]]


def _as_float(value: Any, fallback: float) -> float:
    if isinstance(value, (int, float)):
        return float(value)
    return fallback


def _as_int(value: Any, fallback: int) -> int:
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    return fallback


def _ema(previous: float, current: float, alpha: float = 0.15) -> float:
    return (1 - alpha) * previous + alpha * current


async def ingest_quiz_result(payload: IngestTwinQuizResultRequest, student_id: str) -> IngestTwinQuizResultResponse:
    await ensure_twin_profile_for_student(student_id)

    if payload.subject.strip().lower() != "mathematics":
        return IngestTwinQuizResultResponse(weak_topics=[], records_considered=0)

    cleaned_topic_performance: list[dict[str, int | str]] = []
    for entry in payload.topic_performance:
        topic = entry.topic.strip()
        if topic not in ACTIVE_MATH_TOPICS:
            continue

        cleaned_topic_performance.append(
            {
                "topic": topic,
                "correct": int(entry.correct),
                "total": int(entry.total),
            }
        )

    if not cleaned_topic_performance:
        return IngestTwinQuizResultResponse(weak_topics=[], records_considered=0)

    now = datetime.now(tz=timezone.utc)
    history_doc: dict[str, Any] = {
        "student_id": student_id,
        "subject": "Mathematics",
        "topic_performance": cleaned_topic_performance,
        "created_at": now,
    }

    attempt_id = payload.attempt_id.strip() if isinstance(payload.attempt_id, str) else ""
    if attempt_id:
        history_doc["attempt_id"] = attempt_id
        await MongoDB.ai_twin_topic_history_collection().update_one(
            {"student_id": student_id, "attempt_id": attempt_id},
            {"$setOnInsert": history_doc},
            upsert=True,
        )
    else:
        await MongoDB.ai_twin_topic_history_collection().insert_one(history_doc)

    cursor = (
        MongoDB.ai_twin_topic_history_collection()
        .find({"student_id": student_id, "subject": "Mathematics"})
        .sort("created_at", -1)
        .limit(MAX_HISTORY_RECORDS)
    )
    records = await cursor.to_list(length=MAX_HISTORY_RECORDS)

    weak_topics = _derive_weak_topics_from_history(records)
    await MongoDB.ai_twin_profiles_collection().update_one(
        {"student_id": student_id},
        {
            "$set": {
                "fatigue_trigger_topics": weak_topics,
                "updated_at": now,
            }
        },
    )

    return IngestTwinQuizResultResponse(weak_topics=weak_topics, records_considered=len(records))


async def evaluate_twin(payload: EvaluateTwinRequest, student_id: str) -> EvaluateTwinResponse:
    await ensure_twin_profile_for_student(student_id)
    profile = await MongoDB.ai_twin_profiles_collection().find_one({"student_id": student_id})
    if not profile:
        raise AppException(status_code=500, error="student_profile_not_found", message="Student profile not found")

    avg_focus_span_minutes = _as_float(profile.get("avg_focus_span_minutes"), 25.0)
    avg_time_per_question = _as_float(profile.get("avg_time_per_question"), 30.0)
    fatigue_topics_raw = profile.get("fatigue_trigger_topics")
    if isinstance(fatigue_topics_raw, list):
        fatigue_trigger_topics = [str(topic) for topic in fatigue_topics_raw if str(topic) in ACTIVE_MATH_TOPICS]
    else:
        fatigue_trigger_topics = []
    if not fatigue_trigger_topics:
        fatigue_trigger_topics = DEFAULT_WEAK_TOPICS.copy()
        await MongoDB.ai_twin_profiles_collection().update_one(
            {"student_id": student_id},
            {"$set": {"fatigue_trigger_topics": fatigue_trigger_topics, "updated_at": datetime.now(tz=timezone.utc)}},
        )
    avg_guess_time = _as_float(profile.get("avg_guess_time"), 8.0)

    decision = evaluate_twin_risk(
        TwinSignalInput(
            avg_focus_span_minutes=avg_focus_span_minutes,
            avg_time_per_question=avg_time_per_question,
            fatigue_trigger_topics=fatigue_trigger_topics,
            avg_guess_time=avg_guess_time,
            session_time=payload.session_time,
            current_question_time=payload.current_question_time,
            idle_time=payload.idle_time,
            topic=payload.topic,
            answer_speed=payload.answer_speed,
        )
    )

    is_known_weak_topic = payload.topic in fatigue_trigger_topics
    has_struggle_signal = (
        payload.idle_time >= max(6.0, avg_guess_time)
        or payload.current_question_time >= max(8.0, avg_time_per_question * 0.65)
        or payload.answer_speed >= max(6.0, avg_guess_time)
    )

    final_action = decision.action
    final_reason = decision.reason
    if is_known_weak_topic and has_struggle_signal and decision.action in {"none", "soft_warning"}:
        final_action = "offer_hint"
        final_reason = "current topic is in fatigue trigger topics; signs of struggle detected"

    now = datetime.now(tz=timezone.utc)
    await MongoDB.ai_twin_decisions_collection().insert_one(
        {
            "student_id": student_id,
            "topic": payload.topic,
            "score": decision.score,
            "action": final_action,
            "reason": final_reason,
            "signals": {
                "session_time": payload.session_time,
                "current_question_time": payload.current_question_time,
                "idle_time": payload.idle_time,
                "answer_speed": payload.answer_speed,
            },
            "created_at": now,
        }
    )

    # Continuously adapt profile baselines from live quiz signals.
    updated_focus_span = _ema(avg_focus_span_minutes, max(payload.session_time / 60.0, 1.0))
    updated_avg_time = _ema(avg_time_per_question, max(payload.current_question_time, 1.0))

    guess_observation = max(1.0, min(payload.answer_speed, payload.current_question_time))
    if guess_observation <= avg_time_per_question:
        updated_guess_time = _ema(avg_guess_time, guess_observation)
    else:
        updated_guess_time = avg_guess_time

    profile_update: dict[str, Any] = {
        "avg_focus_span_minutes": round(updated_focus_span, 2),
        "avg_time_per_question": round(updated_avg_time, 2),
        "avg_guess_time": round(updated_guess_time, 2),
        "updated_at": now,
    }

    if final_action == "offer_hint":
        await MongoDB.ai_twin_profiles_collection().update_one(
            {"student_id": student_id},
            {
                "$set": profile_update,
                "$addToSet": {"fatigue_trigger_topics": payload.topic},
            },
        )
    else:
        await MongoDB.ai_twin_profiles_collection().update_one(
            {"student_id": student_id},
            {"$set": profile_update},
        )

    response_reason = final_reason
    if final_action == "offer_hint" and payload.topic in fatigue_trigger_topics:
        response_reason = (
            f"Hey! The AI Twin noticed you usually get stuck around this part of {payload.topic}. "
            "Want a quick recap on the base formula before you answer?"
        )

    return EvaluateTwinResponse(
        score=decision.score,
        action=final_action,
        reason=response_reason,
    )
