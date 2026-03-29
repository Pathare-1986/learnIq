from dataclasses import dataclass


@dataclass(slots=True)
class TwinSignalInput:
    avg_focus_span_minutes: float
    avg_time_per_question: float
    fatigue_trigger_topics: list[str]
    avg_guess_time: float
    session_time: float
    current_question_time: float
    idle_time: float
    topic: str
    answer_speed: float


@dataclass(slots=True)
class TwinDecision:
    score: float
    action: str
    reason: str


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _safe_ratio(value: float, baseline: float, fallback: float) -> float:
    if baseline <= 0:
        return fallback
    return value / baseline


def evaluate_twin_risk(signal: TwinSignalInput) -> TwinDecision:
    focus_limit_seconds = max(60.0, signal.avg_focus_span_minutes * 60.0)
    focus_component = _clamp(_safe_ratio(signal.session_time, focus_limit_seconds, 0.0), 0.0, 1.0)

    weak_topic_component = 1.0 if signal.topic in set(signal.fatigue_trigger_topics) else 0.0

    idle_baseline = max(8.0, signal.avg_guess_time * 2.0)
    idle_component = _clamp(_safe_ratio(signal.idle_time, idle_baseline, 0.0), 0.0, 1.0)

    slow_reference = max(signal.avg_time_per_question, signal.avg_guess_time, 1.0)
    slow_by_speed = _safe_ratio(signal.answer_speed, slow_reference, 0.0)
    slow_by_question = _safe_ratio(signal.current_question_time, slow_reference, 0.0)
    slow_component = _clamp(max(slow_by_speed, slow_by_question), 0.0, 1.0)

    score = _clamp(
        (focus_component * 0.35)
        + (weak_topic_component * 0.25)
        + (idle_component * 0.20)
        + (slow_component * 0.20),
        0.0,
        1.0,
    )

    if score > 0.75:
        action = "force_break"
    elif score >= 0.5:
        action = "offer_hint"
    elif score >= 0.3:
        action = "soft_warning"
    else:
        action = "none"

    reasons: list[str] = []
    if focus_component >= 0.8:
        reasons.append("session is nearing focus span limit")
    if weak_topic_component >= 1.0:
        reasons.append("current topic is in fatigue trigger topics")
    if idle_component >= 0.6:
        reasons.append("idle time is increasing")
    if slow_component >= 0.6:
        reasons.append("response speed is slower than baseline")

    reason = (
        "Student is showing fatigue signs and slow response in weak topic"
        if not reasons
        else "; ".join(reasons)
    )

    return TwinDecision(score=round(score, 2), action=action, reason=reason)
