from fastapi import APIRouter, Query
from services.rag_service import search_chunks

router = APIRouter(prefix="/api/rag", tags=["RAG"])


@router.get("/search")
async def rag_search(
    q: str = Query(..., min_length=1),
    top_k: int = Query(default=5, ge=1, le=20),
):
    hits = search_chunks(query=q, top_k=top_k)
    return {"query": q, "results": hits}
