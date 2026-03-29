from datetime import datetime, timezone

from bson import ObjectId
from pymongo.errors import DuplicateKeyError

from src.core.exceptions import AppException
from src.db.mongo import MongoDB
from src.models.knowledge_graph import (
    KnowledgeGraphResponse,
    PrerequisiteEdgeCreateRequest,
    PrerequisiteEdgeResponse,
    TopicCreateRequest,
    TopicResponse,
)


def _parse_object_id(value: str, field_name: str) -> ObjectId:
    if not ObjectId.is_valid(value):
        raise AppException(status_code=422, error="validation_error", message=f"Invalid {field_name}")
    return ObjectId(value)


class KnowledgeGraphService:
    def __init__(self) -> None:
        self.topics = MongoDB.knowledge_topics_collection()
        self.prerequisites = MongoDB.knowledge_prerequisites_collection()

    async def create_topic(self, payload: TopicCreateRequest) -> TopicResponse:
        doc = {
            "name": payload.name.strip(),
            "created_at": datetime.now(tz=timezone.utc),
        }

        try:
            result = await self.topics.insert_one(doc)
        except DuplicateKeyError as exc:
            raise AppException(status_code=409, error="duplicate_topic", message="Topic already exists") from exc

        return TopicResponse(id=str(result.inserted_id), name=doc["name"], created_at=doc["created_at"])

    async def _validate_topic_exists(self, topic_id: ObjectId, field_name: str) -> None:
        existing = await self.topics.find_one({"_id": topic_id}, {"_id": 1})
        if existing is None:
            raise AppException(status_code=404, error="topic_not_found", message=f"{field_name} does not exist")

    async def _would_create_cycle(self, topic_id: str, prerequisite_id: str) -> bool:
        edges = await self.prerequisites.find({}, {"topic_id": 1, "prerequisite_id": 1}).to_list(length=None)
        adjacency: dict[str, set[str]] = {}

        for edge in edges:
            src = str(edge["topic_id"])
            dst = str(edge["prerequisite_id"])
            adjacency.setdefault(src, set()).add(dst)

        adjacency.setdefault(topic_id, set()).add(prerequisite_id)

        stack = [prerequisite_id]
        visited: set[str] = set()

        while stack:
            node = stack.pop()
            if node == topic_id:
                return True
            if node in visited:
                continue
            visited.add(node)
            stack.extend(adjacency.get(node, set()))

        return False

    async def add_prerequisite(self, payload: PrerequisiteEdgeCreateRequest) -> PrerequisiteEdgeResponse:
        topic_obj_id = _parse_object_id(payload.topic_id, "topic_id")
        prerequisite_obj_id = _parse_object_id(payload.prerequisite_id, "prerequisite_id")

        await self._validate_topic_exists(topic_obj_id, "topic_id")
        await self._validate_topic_exists(prerequisite_obj_id, "prerequisite_id")

        if await self._would_create_cycle(payload.topic_id, payload.prerequisite_id):
            raise AppException(
                status_code=409,
                error="graph_cycle_detected",
                message="This prerequisite link would create a cycle. DAG requires acyclic edges.",
            )

        doc = {
            "topic_id": topic_obj_id,
            "prerequisite_id": prerequisite_obj_id,
            "created_at": datetime.now(tz=timezone.utc),
        }

        try:
            result = await self.prerequisites.insert_one(doc)
        except DuplicateKeyError as exc:
            raise AppException(
                status_code=409,
                error="duplicate_prerequisite",
                message="This topic-prerequisite mapping already exists",
            ) from exc

        return PrerequisiteEdgeResponse(
            id=str(result.inserted_id),
            topic_id=str(topic_obj_id),
            prerequisite_id=str(prerequisite_obj_id),
            created_at=doc["created_at"],
        )

    async def get_graph(self) -> KnowledgeGraphResponse:
        topics_docs = await self.topics.find({}, {"name": 1, "created_at": 1}).sort("created_at", 1).to_list(length=None)
        prereq_docs = await self.prerequisites.find({}, {"topic_id": 1, "prerequisite_id": 1, "created_at": 1}).sort(
            "created_at", 1
        ).to_list(length=None)

        topics = [
            TopicResponse(id=str(doc["_id"]), name=doc["name"], created_at=doc["created_at"])
            for doc in topics_docs
        ]

        prerequisites = [
            PrerequisiteEdgeResponse(
                id=str(doc["_id"]),
                topic_id=str(doc["topic_id"]),
                prerequisite_id=str(doc["prerequisite_id"]),
                created_at=doc["created_at"],
            )
            for doc in prereq_docs
        ]

        return KnowledgeGraphResponse(topics=topics, prerequisites=prerequisites)


def get_knowledge_graph_service() -> KnowledgeGraphService:
    return KnowledgeGraphService()
