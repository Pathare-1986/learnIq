from fastapi import APIRouter, Depends, status

from src.controllers.knowledge_graph_controller import (
    create_prerequisite_controller,
    create_topic_controller,
    get_knowledge_graph_controller,
)
from src.models.knowledge_graph import (
    KnowledgeGraphResponse,
    PrerequisiteEdgeCreateRequest,
    PrerequisiteEdgeResponse,
    TopicCreateRequest,
    TopicResponse,
)
from src.services.knowledge_graph_service import KnowledgeGraphService, get_knowledge_graph_service

router = APIRouter(prefix="/api/knowledge-graph", tags=["Knowledge Graph"])


@router.post("/topics", response_model=TopicResponse, status_code=status.HTTP_201_CREATED)
async def create_topic(
    payload: TopicCreateRequest,
    service: KnowledgeGraphService = Depends(get_knowledge_graph_service),
):
    return await create_topic_controller(payload, service)


@router.post("/prerequisites", response_model=PrerequisiteEdgeResponse, status_code=status.HTTP_201_CREATED)
async def create_prerequisite(
    payload: PrerequisiteEdgeCreateRequest,
    service: KnowledgeGraphService = Depends(get_knowledge_graph_service),
):
    return await create_prerequisite_controller(payload, service)


@router.get("", response_model=KnowledgeGraphResponse, status_code=status.HTTP_200_OK)
async def get_knowledge_graph(service: KnowledgeGraphService = Depends(get_knowledge_graph_service)):
    return await get_knowledge_graph_controller(service)
