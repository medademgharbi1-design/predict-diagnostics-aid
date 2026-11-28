from fastapi import APIRouter

from ..schemas.rag import RagRequest, RagResponse
from ..services.rag_service import RagService


router = APIRouter()
rag_service = RagService()


@router.post("/api/rag/query", response_model=RagResponse)
def rag_query(request: RagRequest) -> RagResponse:
    return rag_service.query(request)

