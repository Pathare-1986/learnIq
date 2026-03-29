from fastapi import APIRouter, HTTPException, Query, status

from src.controllers.workflow_controller import (
    ingest_webhook_controller,
    list_tasks_controller,
    source_summary_controller,
    update_task_status_controller,
)
from src.models.workflow import (
    SourceSummaryResponse,
    TaskListResponse,
    TaskSource,
    TaskStatus,
    UnifiedTask,
    WebhookIngestResponse,
    WebhookTaskIngestRequest,
)

router = APIRouter(prefix="/api/workflow", tags=["Workflow Integration"])


@router.post("/webhooks/{provider}", response_model=WebhookIngestResponse, status_code=status.HTTP_200_OK)
async def ingest_webhook(provider: str, payload: WebhookTaskIngestRequest):
    task = await ingest_webhook_controller(provider=provider, payload=payload)
    return WebhookIngestResponse(accepted=True, task=task)


@router.get("/tasks", response_model=TaskListResponse, status_code=status.HTTP_200_OK)
async def list_tasks(
    status_filter: TaskStatus | None = Query(default=None, alias="status"),
    source_filter: TaskSource | None = Query(default=None, alias="source"),
):
    return await list_tasks_controller(status=status_filter, source=source_filter)


@router.patch("/tasks/{task_id}/status", response_model=UnifiedTask, status_code=status.HTTP_200_OK)
async def patch_task_status(task_id: str, status_payload: dict[str, TaskStatus]):
    next_status = status_payload.get("status")
    if not next_status:
        raise HTTPException(status_code=400, detail="status is required")

    task = await update_task_status_controller(task_id=task_id, status=next_status)
    if not task:
        raise HTTPException(status_code=404, detail="task not found")

    return task


@router.get("/sources/summary", response_model=SourceSummaryResponse, status_code=status.HTTP_200_OK)
async def sources_summary():
    return await source_summary_controller()
