import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestQueryService:
    @pytest.mark.asyncio
    async def test_search_courses(self):
        with patch("app.db.mysql_session.async_session_factory") as mock_factory:
            mock_session = MagicMock()
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = []
            mock_session.execute = AsyncMock(return_value=mock_result)
            mock_factory.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_factory.return_value.__aexit__ = AsyncMock(return_value=None)

            from app.services.query_service import QueryService
            results = await QueryService.search_courses("Python")
            assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_search_courses_handles_error(self):
        with patch("app.db.mysql_session.async_session_factory") as mock_factory:
            mock_factory.side_effect = Exception("DB down")

            from app.services.query_service import QueryService
            results = await QueryService.search_courses("Python")
            assert results == []

    @pytest.mark.asyncio
    async def test_search_questions(self):
        with patch("app.db.mysql_session.async_session_factory") as mock_factory:
            mock_session = MagicMock()
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = []
            mock_session.execute = AsyncMock(return_value=mock_result)
            mock_factory.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_factory.return_value.__aexit__ = AsyncMock(return_value=None)

            from app.services.query_service import QueryService
            results = await QueryService.search_questions("RAG")
            assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_search_questions_with_filters(self):
        with patch("app.db.mysql_session.async_session_factory") as mock_factory:
            mock_session = MagicMock()
            mock_result = MagicMock()
            mock_result.scalars.return_value.all.return_value = []
            mock_session.execute = AsyncMock(return_value=mock_result)
            mock_factory.return_value.__aenter__ = AsyncMock(return_value=mock_session)
            mock_factory.return_value.__aexit__ = AsyncMock(return_value=None)

            from app.services.query_service import QueryService
            results = await QueryService.search_questions("RAG", filters={"question_type": "multiple_choice"})
            assert isinstance(results, list)

    @pytest.mark.asyncio
    async def test_search_questions_handles_error(self):
        with patch("app.db.mysql_session.async_session_factory") as mock_factory:
            mock_factory.side_effect = Exception("DB down")

            from app.services.query_service import QueryService
            results = await QueryService.search_questions("RAG")
            assert results == []
