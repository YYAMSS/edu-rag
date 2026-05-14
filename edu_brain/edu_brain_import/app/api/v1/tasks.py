import asyncio
import json
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user_dep
from app.core.exceptions import TaskNotFoundError
from app.db.session import get_db, async_session_factory
from app.schemas.task import TaskStatusResponse, TaskListResponse
from app.services.task_service import TaskService
from app.models.document import Document, ParseStatus, FileType

router = APIRouter(prefix="/api/v1/tasks")

STEP_LABELS: dict[str, str] = {
    "uploaded": "已上传到 MinIO",
    "converting": "正在使用 MinerU 解析文档",
    "converted": "文档解析已完成，保存在 MinIO",
    "chunking": "正在将文档切分为片段",
    "chunked": "文档分块完成",
    "extracting_entities": "正在使用大模型抽取实体和关系",
    "extracted_entities": "实体和关系抽取完成",
    "storing_neo4j": "正在将实体和关系保存到 Neo4j",
    "embedding": "正在使用 BGE-M3 进行词嵌入",
    "embedded": "词嵌入结束",
    "storing_milvus": "正在将稀疏向量和稠密向量保存到 Milvus",
    "success": "全部处理完成",
    "failed": "处理失败",
}

# 需要 MinerU 转换的文件类型才显示 converting/converted 步骤
FULL_STEPS = [
    "uploaded", "converting", "converted", "chunking", "chunked",
    "extracting_entities", "extracted_entities", "storing_neo4j",
    "embedding", "embedded", "storing_milvus", "success",
]

# Markdown/纯文本 跳过 MinerU 步骤
MARKDOWN_STEPS = [
    "uploaded", "chunking", "chunked",
    "extracting_entities", "extracted_entities", "storing_neo4j",
    "embedding", "embedded", "storing_milvus", "success",
]

# 不需要解析的文件类型（直接读取文本内容）
SKIP_CONVERT_TYPES = {FileType.markdown, FileType.html}


def _step_progress(steps: list[str], current: str) -> int:
    """根据当前步骤和总步骤数计算百分比"""
    if current == "failed":
        return 0
    try:
        idx = steps.index(current)
    except ValueError:
        return 0
    return int((idx + 1) / len(steps) * 100)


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


@router.get("/{task_id}/documents/{document_id}/progress")
async def document_progress(
    task_id: int,
    document_id: int,
    user_id: int = Depends(get_current_user_dep),
):
    async def event_stream():
        # 先查出文件类型，决定步骤列表
        db = async_session_factory()
        try:
            doc = await db.get(Document, document_id)
            file_type = doc.file_type if doc else None
        finally:
            await db.close()

        need_convert = file_type is not None and file_type not in SKIP_CONVERT_TYPES
        steps = FULL_STEPS if need_convert else MARKDOWN_STEPS

        yield f"event: init\ndata: {json.dumps({'steps': [{'key': k, 'label': STEP_LABELS[k]} for k in steps]}, ensure_ascii=False)}\n\n"

        last_status = ""
        while True:
            db = async_session_factory()
            try:
                doc = await db.get(Document, document_id)
                if doc:
                    current = doc.parse_status.value if hasattr(doc.parse_status, 'value') else str(doc.parse_status)
                    error = doc.parse_error

                    if current != last_status:
                        last_status = current
                        data = {
                            "document_id": document_id,
                            "status": current,
                            "label": STEP_LABELS.get(current, current),
                            "progress": _step_progress(steps, current),
                            "error": error,
                        }
                        yield f"event: progress\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"

                        if current in ("success", "failed"):
                            data["done"] = True
                            yield f"event: done\ndata: {json.dumps(data, ensure_ascii=False)}\n\n"
                            break
            finally:
                await db.close()

            await asyncio.sleep(1)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )
