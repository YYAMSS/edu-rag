import pytest
from unittest.mock import patch, AsyncMock, MagicMock
from fastapi.testclient import TestClient


@pytest.fixture
def test_app():
    from app.main import create_app
    app = create_app()
    return app


@pytest.fixture
def client(test_app):
    return TestClient(test_app)


class TestHistoryEndpoints:
    def test_list_sessions_missing_auth(self, client):
        response = client.get("/api/v1/history")
        assert response.status_code == 401

    def test_get_session_detail_missing_auth(self, client):
        response = client.get("/api/v1/history/session-1")
        assert response.status_code == 401

    def test_delete_session_missing_auth(self, client):
        response = client.delete("/api/v1/history/session-1")
        assert response.status_code == 401

    def test_list_sessions_with_params(self, client):
        response = client.get("/api/v1/history?page=1&page_size=20")
        assert response.status_code == 401  # auth required

    def test_list_sessions_invalid_page(self, client):
        response = client.get("/api/v1/history?page=0")
        assert response.status_code == 401  # auth check first
