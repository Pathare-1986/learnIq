from pydantic import BaseModel, Field


class TimelineRequest(BaseModel):
    subject: str = Field(..., min_length=1)
    days_available: int = Field(..., ge=1, le=365)


class TimelineTask(BaseModel):
    topic: str
    hours: int = Field(..., ge=1)


class TimelineDay(BaseModel):
    day: int = Field(..., ge=1)
    total_hours: int = Field(..., ge=0)
    tasks: list[TimelineTask]
