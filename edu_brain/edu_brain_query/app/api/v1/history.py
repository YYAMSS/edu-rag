from fastapi import APIRouter, Depends, HTTPException, Query

from app.api.deps import get_current_user_dep
from app.core.exceptions import SessionNotFoundError

router = APIRouter(tags=["history"])


@router.get("/history")
async def list_sessions(
    page: int = Query(1, ge=1),
    page_size: int = Query(20, ge=1, le=100),
    user_id: int = Depends(get_current_user_dep),
):
    """Get paginated session list."""
    from app.services.history_service import HistoryService

    svc = HistoryService()
    return await svc.get_sessions(user_id, page, page_size)


@router.get("/history/{session_id}")
async def get_session_detail(
    session_id: str,
    user_id: int = Depends(get_current_user_dep),
):
    """Get full session detail."""
    from app.services.history_service import HistoryService

    svc = HistoryService()
    detail = await svc.get_session_detail(session_id)
    if not detail:
        raise SessionNotFoundError()
    return detail


@router.delete("/history/{session_id}", status_code=204)
async def delete_session(
    session_id: str,
    user_id: int = Depends(get_current_user_dep),
):
    """Delete a session."""
    from app.services.history_service import HistoryService

    svc = HistoryService()
    deleted = await svc.delete_session(session_id)
    if not deleted:
        raise SessionNotFoundError()
    return None
