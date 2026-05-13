from fastapi import APIRouter, Depends, HTTPException
from app.api.deps import get_current_user_dep
from app.services.history_service import HistoryService

router = APIRouter(tags=["history"])


@router.get("/history")
async def list_history(
    page: int = 1,
    page_size: int = 10,
    user_id: int = Depends(get_current_user_dep),
):
    svc = HistoryService()
    return await svc.get_sessions(user_id, page=page, page_size=page_size)


@router.get("/history/{session_id}")
async def get_history_detail(
    session_id: str,
    user_id: int = Depends(get_current_user_dep),
):
    svc = HistoryService()
    detail = await svc.get_session_detail(session_id)
    if not detail:
        raise HTTPException(status_code=404, detail="Session not found")
    return detail


@router.delete("/history/{session_id}")
async def delete_history(
    session_id: str,
    user_id: int = Depends(get_current_user_dep),
):
    svc = HistoryService()
    deleted = await svc.delete_session(session_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Session not found")
    return {"message": "Session deleted"}
