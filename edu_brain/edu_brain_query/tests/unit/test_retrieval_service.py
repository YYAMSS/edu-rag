import pytest
from unittest.mock import AsyncMock, MagicMock, patch


class TestRetrievalService:
    @pytest.fixture
    def service(self):
        from app.services.retrieval_service import RetrievalService
        return RetrievalService()

    @pytest.mark.asyncio
    async def test_retrieve_course_search_mode(self, service):
        with patch.object(service, "_course_search", new_callable=AsyncMock) as mock_func:
            mock_func.return_value = [{"course_id": 1, "course_name": "Python"}]
            results = await service.retrieve("Python", "course_search", {})
            assert len(results) == 1
            assert results[0]["course_name"] == "Python"

    @pytest.mark.asyncio
    async def test_retrieve_knowledge_qa_mode(self, service):
        with patch.object(service, "multi_path_retrieve", new_callable=AsyncMock) as mock_func:
            mock_func.return_value = []
            results = await service.retrieve("test", "knowledge_qa", {})
            assert results == []

    @pytest.mark.asyncio
    async def test_retrieve_doc_search_mode(self, service):
        with patch.object(service, "multi_path_retrieve", new_callable=AsyncMock) as mock_func:
            mock_func.return_value = []
            results = await service.retrieve("test", "doc_search", {})
            assert results == []

    @pytest.mark.asyncio
    async def test_retrieve_question_search_mode(self, service):
        with patch.object(service, "_question_search", new_callable=AsyncMock) as mock_func:
            mock_func.return_value = [{"question_id": 1, "content": "test"}]
            results = await service.retrieve("test", "question_search", {})
            assert len(results) == 1

    @pytest.mark.asyncio
    async def test_multi_path_retrieve_empty_results_returns_empty(self, service):
        with patch.object(service, "_get_graph") as mock_graph:
            mock_compiled = MagicMock()
            mock_compiled.ainvoke = AsyncMock(return_value={"fused_results": []})
            mock_graph.return_value = mock_compiled

            results = await service.multi_path_retrieve("query", {})
            assert results == []
