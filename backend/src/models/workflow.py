from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field


TaskSource = Literal["notion", "trello", "asana", "jira", "clickup", "manual", "unknown"]
TaskStatus = Literal["todo", "in_progress", "blocked", "done"]


class WebhookTaskIngestRequest(BaseModel):
    title: str = Field(..., min_length=2, max_length=300)
    description: str | None = Field(default=None, max_length=2000)
    status: TaskStatus = "todo"
    assignee: str | None = Field(default=None, max_length=120)
    due_date: datetime | None = None
    external_id: str | None = Field(default=None, max_length=200)
    metadata: dict[str, Any] | None = None


class UnifiedTask(BaseModel):
    id: str
    title: str
    description: str | None = None
    status: TaskStatus
    source: TaskSource
    assignee: str | None = None
    due_date: datetime | None = None
    external_id: str | None = None
    metadata: dict[str, Any] = {}
    created_at: datetime
    updated_at: datetime


class WebhookIngestResponse(BaseModel):
    accepted: bool
    task: UnifiedTask


class TaskListResponse(BaseModel):
    tasks: list[UnifiedTask]
    total: int


class SourceSummaryItem(BaseModel):
    source: TaskSource
    count: int


class SourceSummaryResponse(BaseModel):
    sources: list[SourceSummaryItem]
