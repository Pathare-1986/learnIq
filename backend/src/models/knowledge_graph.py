from datetime import datetime

from pydantic import BaseModel, Field, field_validator


class TopicCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=120)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Topic name cannot be empty")
        return cleaned


class TopicResponse(BaseModel):
    id: str
    name: str
    created_at: datetime


class PrerequisiteEdgeCreateRequest(BaseModel):
    topic_id: str
    prerequisite_id: str

    @field_validator("prerequisite_id")
    @classmethod
    def validate_not_self(cls, value: str, info):
        topic_id = info.data.get("topic_id")
        if topic_id and topic_id == value:
            raise ValueError("A topic cannot depend on itself")
        return value


class PrerequisiteEdgeResponse(BaseModel):
    id: str
    topic_id: str
    prerequisite_id: str
    created_at: datetime


class KnowledgeGraphResponse(BaseModel):
    topics: list[TopicResponse]
    prerequisites: list[PrerequisiteEdgeResponse]
