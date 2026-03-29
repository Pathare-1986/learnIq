from src.models.knowledge_graph import (
    KnowledgeGraphResponse,
    PrerequisiteEdgeCreateRequest,
    PrerequisiteEdgeResponse,
    TopicCreateRequest,
    TopicResponse,
)
from src.services.knowledge_graph_service import KnowledgeGraphService


async def create_topic_controller(
    payload: TopicCreateRequest,
    service: KnowledgeGraphService,
) -> TopicResponse:
    return await service.create_topic(payload)


async def create_prerequisite_controller(
    payload: PrerequisiteEdgeCreateRequest,
    service: KnowledgeGraphService,
) -> PrerequisiteEdgeResponse:
    return await service.add_prerequisite(payload)


async def get_knowledge_graph_controller(service: KnowledgeGraphService) -> KnowledgeGraphResponse:
    return await service.get_graph()
