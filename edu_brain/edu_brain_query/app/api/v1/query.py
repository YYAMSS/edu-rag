from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse

from app.api.deps import get_current_user_dep
from app.schemas.query import ChatRequest

router = APIRouter(tags=["query"])


@router.post("/query/chat")
async def chat_query(
    request: ChatRequest,
    user_id: int = Depends(get_current_user_dep),
):
    """Knowledge Q&A with SSE streaming response."""
    from app.services.llm_service import LLMService

    llm_service = LLMService()

    return StreamingResponse(
        llm_service.stream_to_sse(request),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
