from typing import Literal

from pydantic import BaseModel, Field


TwinAction = Literal["none", "soft_warning", "offer_hint", "force_break"]


class EvaluateTwinRequest(BaseModel):
    topic: str = Field(..., min_length=1, max_length=120)
    session_time: float = Field(..., ge=0, description="Elapsed session time in seconds")
    current_question_time: float = Field(..., ge=0, description="Time spent on current question in seconds")
    idle_time: float = Field(..., ge=0, description="User idle time in seconds")
    answer_speed: float = Field(..., ge=0, description="Seconds taken to answer current question")


class EvaluateTwinResponse(BaseModel):
    score: float = Field(..., ge=0, le=1)
    action: TwinAction
    reason: str


class TopicPerformance(BaseModel):
    topic: str = Field(..., min_length=1, max_length=120)
    correct: int = Field(..., ge=0)
    total: int = Field(..., ge=1)


class IngestTwinQuizResultRequest(BaseModel):
    subject: str = Field(..., min_length=1, max_length=50)
    attempt_id: str | None = Field(default=None, max_length=120)
    topic_performance: list[TopicPerformance] = Field(default_factory=list)


class IngestTwinQuizResultResponse(BaseModel):
    weak_topics: list[str]
    records_considered: int = Field(..., ge=0)
