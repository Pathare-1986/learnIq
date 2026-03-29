from typing import Optional

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING, DESCENDING

from src.core.config import settings


class MongoDB:
    client: Optional[AsyncIOMotorClient] = None
    database: Optional[AsyncIOMotorDatabase] = None

    @classmethod
    async def connect(cls) -> None:
        cls.client = AsyncIOMotorClient(settings.mongo_uri)
        cls.database = cls.client[settings.mongo_db_name]
        await cls.ensure_indexes()

    @classmethod
    async def close(cls) -> None:
        if cls.client is not None:
            cls.client.close()
        cls.client = None
        cls.database = None

    @classmethod
    def get_database(cls) -> AsyncIOMotorDatabase:
        if cls.database is None:
            raise RuntimeError("Database is not initialized")
        return cls.database

    @classmethod
    def users_collection(cls):
        return cls.get_database().get_collection("users")

    @classmethod
    def root_cause_predictions_collection(cls):
        return cls.get_database().get_collection("root_cause_predictions")

    @classmethod
    def cognitive_logs_collection(cls):
        return cls.get_database().get_collection("cognitive_logs")

    @classmethod
    def knowledge_topics_collection(cls):
        return cls.get_database().get_collection("knowledge_topics")

    @classmethod
    def knowledge_prerequisites_collection(cls):
        return cls.get_database().get_collection("knowledge_prerequisites")

    @classmethod
    def workflow_tasks_collection(cls):
        return cls.get_database().get_collection("workflow_tasks")

    @classmethod
    def workflow_webhook_logs_collection(cls):
        return cls.get_database().get_collection("workflow_webhook_logs")

    @classmethod
    def ai_twin_profiles_collection(cls):
        return cls.get_database().get_collection("ai_twin_profiles")

    @classmethod
    def ai_twin_decisions_collection(cls):
        return cls.get_database().get_collection("ai_twin_decisions")

    @classmethod
    def ai_twin_topic_history_collection(cls):
        return cls.get_database().get_collection("ai_twin_topic_history")

    @classmethod
    async def ensure_indexes(cls) -> None:
        await cls.users_collection().create_index([("email", ASCENDING)], unique=True)
        await cls.root_cause_predictions_collection().create_index([("created_at", DESCENDING)])
        await cls.cognitive_logs_collection().create_index([("session_id", ASCENDING), ("elapsed_seconds", ASCENDING)])
        await cls.knowledge_topics_collection().create_index([("name", ASCENDING)], unique=True)
        await cls.knowledge_prerequisites_collection().create_index(
            [("topic_id", ASCENDING), ("prerequisite_id", ASCENDING)],
            unique=True,
        )
        await cls.workflow_tasks_collection().create_index([("external_id", ASCENDING), ("source", ASCENDING)], unique=True)
        await cls.workflow_tasks_collection().create_index([("created_at", DESCENDING)])
        await cls.workflow_tasks_collection().create_index([("status", ASCENDING)])
        await cls.workflow_webhook_logs_collection().create_index([("received_at", DESCENDING)])
        await cls.ai_twin_profiles_collection().create_index([("student_id", ASCENDING)], unique=True)
        await cls.ai_twin_decisions_collection().create_index([("student_id", ASCENDING), ("created_at", DESCENDING)])
        await cls.ai_twin_topic_history_collection().create_index([("student_id", ASCENDING), ("created_at", DESCENDING)])
        await cls.ai_twin_topic_history_collection().create_index(
            [("student_id", ASCENDING), ("attempt_id", ASCENDING)],
            unique=True,
            sparse=True,
        )
