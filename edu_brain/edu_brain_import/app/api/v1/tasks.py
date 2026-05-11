from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_dep
from app.core.exceptions import TaskNotFoundError
from app.db.session import get_db
from app.schemas.task import TaskStatusResponse, TaskListResponse
from app.services.task_service import TaskService

router = APIRouter(prefix="/api/v1/tasks")


@router.get("/{task_id}", response_model=TaskStatusResponse)
async def get_task(
    task_id: int,
    user_id: int = Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    try:
        return await TaskService.get_task(db, task_id)
    except TaskNotFoundError as e:
        raise HTTPException(status_code=404, detail=e.detail)


@router.get("/", response_model=TaskListResponse)
async def list_tasks(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=10, ge=1, le=50),
    status: str | None = Query(default=None),
    user_id: int = Depends(get_current_user_dep),
    db: AsyncSession = Depends(get_db),
):
    return await TaskService.get_tasks(db, page=page, page_size=page_size, status=status)
