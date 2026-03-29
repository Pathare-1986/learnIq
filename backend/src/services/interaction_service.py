import asyncio
from collections import Counter
from datetime import datetime, timezone
from typing import Any

from src.core.exceptions import AppException
from src.models.interaction import (
    InteractionSessionIngestRequest,
    InteractionSummaryResponse,
)


_interaction_session_store: dict[str, dict[str, Any]] = {}
_store_lock = asyncio.Lock()


def _safe_divide(numerator: float, denominator: float) -> float:
    if denominator <= 0:
        return 0.0
    return numerator / denominator


def _build_summary(session_payload: dict[str, Any], consumed: bool) -> InteractionSummaryResponse:
    events = session_payload.get("events", [])
    camera_timeline = session_payload.get("camera_timeline", [])
    cognitive_data = session_payload.get("cognitive_data", [])

    topic_counter: Counter[str] = Counter()
    for event in events:
        topic = event.get("topic")
        if isinstance(topic, str) and topic:
            topic_counter[topic] += 1

    option_change_events = sum(1 for event in events if event.get("event_type") == "option_change")

    avg_first_click = _safe_divide(
        sum(float(item.get("timeToFirstClick", 0)) for item in cognitive_data),
        len(cognitive_data),
    )
    avg_time_taken = _safe_divide(
        sum(float(item.get("timeTaken", 0)) for item in cognitive_data),
        len(cognitive_data),
    )

    state_counter: Counter[str] = Counter()
    away_samples = 0
    focus_samples = 0

    for sample in camera_timeline:
        state = str(sample.get("state") or "unknown").lower()
        state_counter[state] += 1
        if state == "away":
            away_samples += 1
        if state == "focus":
            focus_samples += 1

    total_camera_samples = len(camera_timeline)

    dominant_state = "unknown"
    if state_counter:
        dominant_state = state_counter.most_common(1)[0][0]

    started_at = int(session_payload.get("started_at") or 0)
    finished_at = int(session_payload.get("finished_at") or 0)
    duration_seconds = max(0.0, (finished_at - started_at) / 1000.0)

    return InteractionSummaryResponse(
        session_id=str(session_payload.get("session_id") or ""),
        subject=session_payload.get("subject"),
        total_questions=int(session_payload.get("total_questions") or 0),
        score=int(session_payload.get("score") or 0),
        total_events=len(events),
        duration_seconds=duration_seconds,
        option_change_events=option_change_events,
        avg_time_to_first_click_ms=avg_first_click,
        avg_time_taken_ms=avg_time_taken,
        camera_focus_ratio=_safe_divide(focus_samples, total_camera_samples),
        camera_away_ratio=_safe_divide(away_samples, total_camera_samples),
        dominant_camera_state=dominant_state,
        topic_event_counts=dict(topic_counter),
        consumed=consumed,
    )


async def ingest_interaction_session(payload: InteractionSessionIngestRequest) -> int:
    session_data = payload.model_dump()
    session_data["updated_at"] = datetime.now(tz=timezone.utc).isoformat()

    async with _store_lock:
        _interaction_session_store[payload.session_id] = session_data

    return len(payload.events)


async def get_interaction_summary(session_id: str, consume: bool) -> InteractionSummaryResponse:
    async with _store_lock:
        stored = _interaction_session_store.get(session_id)
        if not stored:
            raise AppException(
                status_code=404,
                error="interaction_not_found",
                message="Interaction session is not available or already consumed.",
            )

        if consume:
            stored = _interaction_session_store.pop(session_id)

    if not stored:
        raise AppException(
            status_code=404,
            error="interaction_not_found",
            message="Interaction session is not available or already consumed.",
        )

    return _build_summary(stored, consumed=consume)
