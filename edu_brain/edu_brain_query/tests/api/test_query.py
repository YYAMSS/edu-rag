import pytest
from unittest.mock import AsyncMock, patch, MagicMock
from fastapi.testclient import TestClient


@pytest.fixture
def test_app():
    from app.main import create_app
    app = create_app()
    return app


@pytest.fixture
def client(test_app):
    return TestClient(test_app)


class TestQueryEndpoint:
    def test_chat_query_missing_query_param(self, client):
        """Test that missing required 'query' field returns 422."""
        response = client.post("/api/v1/query/chat", json={
            "mode": "knowledge_qa",
        })
        assert response.status_code == 422

    def test_chat_query_invalid_mode(self, client):
        """Test that invalid mode returns 422 validation error."""
        response = client.post("/api/v1/query/chat", json={
            "query": "test",
            "mode": "invalid_mode",
        })
        assert response.status_code == 422

    def test_chat_query_valid_request_accepted(self, client):
        """Test that a valid request schema is accepted (not 422)."""
        with patch("app.api.v1.query.LLMService") as mock_llm:
            mock_instance = MagicMock()
            mock_instance.stream_to_sse = MagicMock(return_value=iter([]))
            mock_llm.return_value = mock_instance

            response = client.post("/api/v1/query/chat", json={
                "query": "test query",
                "mode": "knowledge_qa",
                "stream": False,
            })
            assert response.status_code != 422

    def test_chat_query_with_filters_accepted(self, client):
        """Test that request with filters passes validation."""
        with patch("app.api.v1.query.LLMService") as mock_llm:
            mock_instance = MagicMock()
            mock_instance.stream_to_sse = MagicMock(return_value=iter([]))
            mock_llm.return_value = mock_instance

            response = client.post("/api/v1/query/chat", json={
                "query": "test",
                "mode": "knowledge_qa",
                "filters": {
                    "course_id": 1,
                    "chapter_name": "第一章",
                    "content_type": ["course_intro"],
                },
            })
            assert response.status_code != 422

    def test_chat_query_doc_search_mode_accepted(self, client):
        """Test doc_search mode passes validation."""
        with patch("app.api.v1.query.LLMService") as mock_llm:
            mock_instance = MagicMock()
            mock_instance.stream_to_sse = MagicMock(return_value=iter([]))
            mock_llm.return_value = mock_instance

            response = client.post("/api/v1/query/chat", json={
                "query": "test",
                "mode": "doc_search",
            })
            assert response.status_code != 422

    def test_chat_query_question_search_mode_accepted(self, client):
        """Test question_search mode passes validation."""
        with patch("app.api.v1.query.LLMService") as mock_llm:
            mock_instance = MagicMock()
            mock_instance.stream_to_sse = MagicMock(return_value=iter([]))
            mock_llm.return_value = mock_instance

            response = client.post("/api/v1/query/chat", json={
                "query": "test",
                "mode": "question_search",
            })
            assert response.status_code != 422
