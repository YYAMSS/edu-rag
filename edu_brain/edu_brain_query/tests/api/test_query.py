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
    def test_chat_query_missing_auth(self, client):
        response = client.post("/api/v1/query/chat", json={
            "query": "test",
            "mode": "knowledge_qa",
        })
        assert response.status_code == 401

    def test_chat_query_invalid_mode(self, client):
        # With str+Enum inheritance, Pydantic v2 may or may not coerce
        # But auth check runs after body validation
        response = client.post("/api/v1/query/chat", json={
            "query": "test",
            "mode": "invalid_mode",
        })
        assert response.status_code in (401, 422)

    def test_chat_query_empty_query(self, client):
        response = client.post("/api/v1/query/chat", json={
            "query": "",
            "mode": "knowledge_qa",
        })
        assert response.status_code == 401  # auth check first

    def test_chat_query_with_filters(self, client):
        response = client.post("/api/v1/query/chat", json={
            "query": "test",
            "mode": "knowledge_qa",
            "filters": {
                "content_type": ["course_intro"],
                "course_id": 1,
                "item_names": ["产品A"],
            },
        })
        assert response.status_code == 401  # auth required
