from typing import Any

from pydantic import BaseModel, Field


class InteractionEvent(BaseModel):
    event_type: str = Field(..., min_length=1, max_length=80)
    event_timestamp: int = Field(..., ge=0)
    question_id: int | None = None
    topic: str | None = Field(default=None, max_length=120)
    metadata: dict[str, Any] | None = None


class InteractionCognitiveRecord(BaseModel):
    questionId: int
    topic: str
    isCorrect: bool
    timeTaken: int = Field(..., ge=0)
    timeToFirstClick: int = Field(..., ge=0)
    optionChangeCount: int = Field(..., ge=0)
    remainingTime: int = Field(..., ge=0)


class InteractionCameraRecord(BaseModel):
    elapsedSeconds: int = Field(..., ge=0)
    state: str = Field(..., min_length=1, max_length=40)
    faceDetected: bool


class InteractionSessionIngestRequest(BaseModel):
    session_id: str = Field(..., min_length=6, max_length=128)
    subject: str | None = Field(default=None, max_length=60)
    started_at: int = Field(..., ge=0)
    finished_at: int = Field(..., ge=0)
    total_questions: int = Field(..., ge=0)
    score: int = Field(..., ge=0)
    events: list[InteractionEvent] = Field(default_factory=list)
    cognitive_data: list[InteractionCognitiveRecord] = Field(default_factory=list)
    camera_timeline: list[InteractionCameraRecord] = Field(default_factory=list)


class InteractionSessionIngestResponse(BaseModel):
    accepted: bool
    session_id: str
    event_count: int


class InteractionSummaryResponse(BaseModel):
    session_id: str
    subject: str | None = None
    total_questions: int
    score: int
    total_events: int
    duration_seconds: float
    option_change_events: int
    avg_time_to_first_click_ms: float
    avg_time_taken_ms: float
    camera_focus_ratio: float
    camera_away_ratio: float
    dominant_camera_state: str
    topic_event_counts: dict[str, int]
    consumed: bool = False
