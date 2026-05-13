class QueryService:
    """Service for searching courses, documents, and questions from MySQL."""

    @staticmethod
    async def search_courses(query: str, limit: int = 10) -> list[dict]:
        """Search courses by name keyword."""
        try:
            from sqlalchemy import select
            from app.db.mysql_session import async_session_factory
            from app.models.course import Course

            async with async_session_factory() as session:
                stmt = select(Course).where(Course.course_name.contains(query)).limit(limit)
                result = await session.execute(stmt)
                rows = result.scalars().all()
                return [
                    {
                        "course_id": r.id,
                        "course_name": r.course_name,
                        "course_code": r.course_code or "",
                        "description": r.description or "",
                    }
                    for r in rows
                ]
        except Exception:
            return []

    @staticmethod
    async def search_questions(query: str, filters: dict | None = None, limit: int = 20) -> list[dict]:
        """Search questions by keyword with optional filters."""
        try:
            from sqlalchemy import select
            from app.db.mysql_session import async_session_factory
            from app.models.question import Question

            async with async_session_factory() as session:
                stmt = select(Question).where(Question.content.contains(query)).limit(limit)
                if filters:
                    question_type = filters.get("question_type")
                    if question_type:
                        stmt = stmt.where(Question.question_type == question_type)
                result = await session.execute(stmt)
                rows = result.scalars().all()
                return [
                    {
                        "question_id": r.id,
                        "question_code": r.question_code,
                        "question_type": r.question_type,
                        "content": r.content,
                        "answer": r.answer,
                        "explanation": r.explanation,
                    }
                    for r in rows
                ]
        except Exception:
            return []
