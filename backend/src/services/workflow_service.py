from datetime import datetime, timezone
from typing import Any

from bson import ObjectId
from pymongo import ReturnDocument

from src.db.mongo import MongoDB
from src.models.workflow import (
    SourceSummaryItem,
    SourceSummaryResponse,
    TaskListResponse,
    TaskSource,
    TaskStatus,
    UnifiedTask,
    WebhookTaskIngestRequest,
)


VALID_SOURCES: set[str] = {"notion", "trello", "asana", "jira", "clickup", "manual", "unknown"}


def _as_task_source(provider: str) -> TaskSource:
    normalized = provider.strip().lower()
    return normalized if normalized in VALID_SOURCES else "unknown"


def _to_unified_task(document: dict[str, Any]) -> UnifiedTask:
    return UnifiedTask(
        id=str(document["_id"]),
        title=str(document.get("title", "")),
        description=document.get("description"),
        status=document.get("status", "todo"),
        source=document.get("source", "unknown"),
        assignee=document.get("assignee"),
        due_date=document.get("due_date"),
        external_id=document.get("external_id"),
        metadata=document.get("metadata") or {},
        created_at=document.get("created_at") or datetime.now(tz=timezone.utc),
        updated_at=document.get("updated_at") or datetime.now(tz=timezone.utc),
    )


async def ingest_webhook_task(provider: str, payload: WebhookTaskIngestRequest) -> UnifiedTask:
    source = _as_task_source(provider)
    now = datetime.now(tz=timezone.utc)

    insert_payload: dict[str, Any] = {
        "title": payload.title,
        "description": payload.description,
        "status": payload.status,
        "source": source,
        "assignee": payload.assignee,
        "due_date": payload.due_date,
        "external_id": payload.external_id,
        "metadata": payload.metadata or {},
        "updated_at": now,
    }

    if payload.external_id:
        result = await MongoDB.workflow_tasks_collection().find_one_and_update(
            {"external_id": payload.external_id, "source": source},
            {
                "$set": insert_payload,
                "$setOnInsert": {"created_at": now},
            },
            upsert=True,
            return_document=ReturnDocument.AFTER,
        )

        if result is None:
            # If the driver returns None for an upserted document in this configuration,
            # fetch it explicitly.
            result = await MongoDB.workflow_tasks_collection().find_one(
                {"external_id": payload.external_id, "source": source}
            )
    else:
        insert_payload["created_at"] = now
        inserted = await MongoDB.workflow_tasks_collection().insert_one(insert_payload)
        result = await MongoDB.workflow_tasks_collection().find_one({"_id": inserted.inserted_id})

    await MongoDB.workflow_webhook_logs_collection().insert_one(
        {
            "provider": source,
            "received_at": now,
            "payload": payload.model_dump(),
        }
    )

    if result is None:
        result = {
            "_id": ObjectId(),
            **insert_payload,
            "created_at": now,
        }

    return _to_unified_task(result)


async def list_unified_tasks(status: TaskStatus | None = None, source: TaskSource | None = None) -> TaskListResponse:
    query: dict[str, Any] = {}
    if status:
        query["status"] = status
    if source:
        query["source"] = source

    tasks: list[UnifiedTask] = []
    cursor = MongoDB.workflow_tasks_collection().find(query).sort("created_at", -1)
    async for document in cursor:
        tasks.append(_to_unified_task(document))

    return TaskListResponse(tasks=tasks, total=len(tasks))


async def update_task_status(task_id: str, status: TaskStatus) -> UnifiedTask | None:
    try:
        object_id = ObjectId(task_id)
    except Exception:
        return None

    document = await MongoDB.workflow_tasks_collection().find_one_and_update(
        {"_id": object_id},
        {
            "$set": {
                "status": status,
                "updated_at": datetime.now(tz=timezone.utc),
            }
        },
        return_document=ReturnDocument.AFTER,
    )

    if not document:
        return None

    return _to_unified_task(document)


async def get_source_summary() -> SourceSummaryResponse:
    pipeline = [
        {"$group": {"_id": "$source", "count": {"$sum": 1}}},
        {"$sort": {"count": -1}},
    ]

    items: list[SourceSummaryItem] = []
    async for row in MongoDB.workflow_tasks_collection().aggregate(pipeline):
        source = str(row.get("_id") or "unknown")
        items.append(
            SourceSummaryItem(
                source=_as_task_source(source),
                count=int(row.get("count") or 0),
            )
        )

    return SourceSummaryResponse(sources=items)
