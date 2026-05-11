from fastapi import APIRouter, Depends

from app.api.deps import get_current_user_dep
from app.schemas.search import (
    CourseSearchRequest,
    CourseSearchResponse,
    DocSearchRequest,
    DocSearchResponse,
    QuestionSearchRequest,
    QuestionSearchResponse,
)

router = APIRouter(tags=["search"])


@router.post("/search/courses", response_model=CourseSearchResponse)
async def search_courses(
    request: CourseSearchRequest,
    user_id: int = Depends(get_current_user_dep),
):
    from app.services.retrieval_service import RetrievalService

    svc = RetrievalService()
    results = await svc.retrieve(request.query, "course_search", {})
    return CourseSearchResponse(query=request.query, results=results, total=len(results))


@router.post("/search/documents", response_model=DocSearchResponse)
async def search_documents(
    request: DocSearchRequest,
    user_id: int = Depends(get_current_user_dep),
):
    from app.services.retrieval_service import RetrievalService

    svc = RetrievalService()
    filters = {}
    if request.course_id:
        filters["course_id"] = request.course_id
    if request.content_type:
        filters["content_type"] = request.content_type
    results = await svc.multi_path_retrieve(request.query, filters)
    items = [
        {
            "chunk_id": getattr(r, "chunk_id", ""),
            "item_name": getattr(r, "item_name", ""),
            "file_name": getattr(r, "file_name", ""),
            "course_name": getattr(r, "course_name", ""),
            "chapter_name": getattr(r, "chapter_name", ""),
            "text": r.text if hasattr(r, "text") else str(r),
            "score": r.score,
        }
        for r in results
    ]
    return DocSearchResponse(query=request.query, results=items, total=len(items))


@router.post("/search/questions", response_model=QuestionSearchResponse)
async def search_questions(
    request: QuestionSearchRequest,
    user_id: int = Depends(get_current_user_dep),
):
    from app.services.retrieval_service import RetrievalService

    svc = RetrievalService()
    filters = {}
    if request.question_type:
        filters["question_type"] = request.question_type
    if request.course_id:
        filters["course_id"] = request.course_id
    if request.difficulty is not None:
        filters["difficulty"] = request.difficulty
    results = await svc.retrieve(request.query, "question_search", filters)
    return QuestionSearchResponse(query=request.query, results=results, total=len(results))
