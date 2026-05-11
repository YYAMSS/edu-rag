from app.config import settings


class RetrievalService:
    """Route retrieval requests to the appropriate strategy."""

    def __init__(self):
        self._graph = None

    async def _get_graph(self):
        if self._graph is None:
            from app.graph.retrieval_graph import build_retrieval_graph
            self._graph = build_retrieval_graph()
        return self._graph

    async def retrieve(self, query: str, mode: str, filters: dict | None = None):
        """Main routing entry point. Returns results based on retrieval mode.

        - course_search: direct MySQL query
        - doc_search / question_search / knowledge_qa: multi-path retrieval
        """
        from app.schemas.query import RetrievalModeEnum

        mode_enum = RetrievalModeEnum(mode) if isinstance(mode, str) else mode

        match mode_enum:
            case RetrievalModeEnum.COURSE_SEARCH:
                return await self._course_search(query, filters or {})
            case RetrievalModeEnum.DOC_SEARCH:
                return await self.multi_path_retrieve(query, filters or {})
            case RetrievalModeEnum.QUESTION_SEARCH:
                return await self._question_search(query, filters or {})
            case RetrievalModeEnum.KNOWLEDGE_QA:
                return await self.multi_path_retrieve(query, filters or {})
            case _:
                raise ValueError(f"Unknown retrieval mode: {mode}")

    async def multi_path_retrieve(self, query: str, filters: dict | None = None) -> list:
        """Execute full multi-path retrieval: LangGraph → Join → RRF → Rerank.

        Returns a list of RerankResult objects sorted by relevance.
        """
        if filters is None:
            filters = {}

        state = {
            "rewritten_query": query,
            "filters": filters,
            "top_k": settings.HYBRID_SEARCH_TOP_K,
        }

        graph = await self._get_graph()
        result = await graph.ainvoke(state)

        fused_results = result.get("fused_results", [])
        if not fused_results:
            return []

        # Rerank
        from app.services.rerank_service import RerankService

        candidates = [r.content for r in fused_results]
        reranker = RerankService()
        reranked = reranker.rerank(query, candidates, top_k=settings.RERANK_TOP_K)

        # Check if best score is below threshold → web search fallback
        if reranked and reranked[0].score < settings.RERANK_THRESHOLD:
            return []

        return reranked

    async def _course_search(self, query: str, filters: dict) -> list:
        """Direct MySQL search on courses table."""
        try:
            from sqlalchemy import select
            from app.db.mysql_session import async_session_factory
            from app.models.course import Course

            async with async_session_factory() as session:
                stmt = select(Course).where(Course.course_name.contains(query)).limit(10)
                result = await session.execute(stmt)
                rows = result.scalars().all()
                return [
                    {
                        "course_id": r.id,
                        "course_name": r.course_name,
                        "course_code": r.course_code or "",
                        "description": r.description or "",
                        "target_audience": r.target_audience or "",
                        "chapter_count": r.chapter_count or 0,
                    }
                    for r in rows
                ]
        except Exception:
            return []

    async def _question_search(self, query: str, filters: dict) -> list:
        """Search questions table by keyword."""
        try:
            from sqlalchemy import select
            from app.db.mysql_session import async_session_factory
            from app.models.question import Question

            async with async_session_factory() as session:
                stmt = select(Question).where(Question.content.contains(query)).limit(20)
                question_type = filters.get("question_type")
                if question_type:
                    stmt = stmt.where(Question.question_type == question_type)
                question_bank = filters.get("question_bank_name")
                if question_bank:
                    stmt = stmt.where(Question.question_bank_name == question_bank)
                result = await session.execute(stmt)
                rows = result.scalars().all()
                return [
                    {
                        "question_id": r.id,
                        "question_code": r.question_code,
                        "question_type": r.question_type,
                        "content": r.content,
                        "options": r.options,
                        "answer": r.answer,
                        "explanation": r.explanation,
                        "course_name": "",
                        "difficulty": r.difficulty or 0,
                    }
                    for r in rows
                ]
        except Exception:
            return []
