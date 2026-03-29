from src.models.workflow import (
    SourceSummaryResponse,
    TaskListResponse,
    TaskSource,
    TaskStatus,
    UnifiedTask,
    WebhookTaskIngestRequest,
)
from src.services.workflow_service import (
    get_source_summary,
    ingest_webhook_task,
    list_unified_tasks,
    update_task_status,
)


async def ingest_webhook_controller(provider: str, payload: WebhookTaskIngestRequest) -> UnifiedTask:
    return await ingest_webhook_task(provider, payload)


async def list_tasks_controller(status: TaskStatus | None, source: TaskSource | None) -> TaskListResponse:
    return await list_unified_tasks(status=status, source=source)


async def update_task_status_controller(task_id: str, status: TaskStatus) -> UnifiedTask | None:
    return await update_task_status(task_id=task_id, status=status)


async def source_summary_controller() -> SourceSummaryResponse:
    return await get_source_summary()
