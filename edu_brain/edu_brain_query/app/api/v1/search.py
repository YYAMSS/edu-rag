from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from app.api.deps import get_current_user_dep
from app.db.mysql_session import get_db
from app.schemas.search import CourseSearchRequest, DocSearchRequest, QuestionSearchRequest
from app.services.query_service import QueryService

router = APIRouter(tags=["search"])


@router.post("/search/courses")
async def search_courses(
    request: CourseSearchRequest,
    user_id: int = Depends(get_current_user_dep),
):
    results = await QueryService.search_courses(request.query, request.top_k)
    return {"query": request.query, "results": results, "total": len(results)}


@router.post("/search/documents")
async def search_documents(
    request: DocSearchRequest,
    user_id: int = Depends(get_current_user_dep),
):
    # QueryService.search_questions-style approach for documents
    # For now, return empty results as document search requires Milvus
    return {"query": request.query, "results": [], "total": 0}


@router.post("/search/questions")
async def search_questions(
    request: QuestionSearchRequest,
    user_id: int = Depends(get_current_user_dep),
):
    filters = {}
    if request.question_type:
        filters["question_type"] = request.question_type
    if request.course_id:
        filters["course_id"] = request.course_id
    if request.difficulty is not None:
        filters["difficulty"] = request.difficulty

    results = await QueryService.search_questions(
        request.query,
        filters=filters if filters else None,
        limit=request.top_k,
    )
    return {"query": request.query, "results": results, "total": len(results)}
