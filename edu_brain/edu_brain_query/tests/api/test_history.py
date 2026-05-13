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
    def test_list_history_invalid_page_type(self, client):
        """Test that invalid page type returns 422."""
        response = client.get("/api/v1/history?page=abc")
        assert response.status_code == 422

    def test_list_history_invalid_page_size_type(self, client):
        """Test that invalid page_size type returns 422."""
        response = client.get("/api/v1/history?page_size=abc")
        assert response.status_code == 422

    def test_list_history_valid_request_accepted(self, client):
        """Test that GET /history with valid params returns 200."""
        mock_sessions = {"total": 0, "sessions": []}

        with patch("app.api.v1.history.HistoryService") as mock_svc_cls:
            mock_svc = MagicMock()
            mock_svc.get_sessions = AsyncMock(return_value=mock_sessions)
            mock_svc_cls.return_value = mock_svc

            response = client.get("/api/v1/history?page=1&page_size=10")
            assert response.status_code == 200
            assert response.json() == mock_sessions

    def test_get_session_detail_accepted(self, client):
        """Test GET /history/{session_id} returns 200 when session exists."""
        mock_detail = {
            "session_id": "test-123",
            "messages": [],
            "created_at": "2024-01-01T00:00:00",
        }

        with patch("app.api.v1.history.HistoryService") as mock_svc_cls:
            mock_svc = MagicMock()
            mock_svc.get_session_detail = AsyncMock(return_value=mock_detail)
            mock_svc_cls.return_value = mock_svc

            response = client.get("/api/v1/history/test-123")
            assert response.status_code == 200
            assert response.json() == mock_detail

    def test_get_session_detail_not_found(self, client):
        """Test GET /history/{session_id} returns 404 when not found."""
        with patch("app.api.v1.history.HistoryService") as mock_svc_cls:
            mock_svc = MagicMock()
            mock_svc.get_session_detail = AsyncMock(return_value=None)
            mock_svc_cls.return_value = mock_svc

            response = client.get("/api/v1/history/nonexistent")
            assert response.status_code == 404

    def test_delete_session_accepted(self, client):
        """Test DELETE /history/{session_id} returns 200 on success."""
        with patch("app.api.v1.history.HistoryService") as mock_svc_cls:
            mock_svc = MagicMock()
            mock_svc.delete_session = AsyncMock(return_value=True)
            mock_svc_cls.return_value = mock_svc

            response = client.delete("/api/v1/history/test-123")
            assert response.status_code == 200
            assert response.json() == {"message": "Session deleted"}

    def test_delete_session_not_found(self, client):
        """Test DELETE /history/{session_id} returns 404 when not found."""
        with patch("app.api.v1.history.HistoryService") as mock_svc_cls:
            mock_svc = MagicMock()
            mock_svc.delete_session = AsyncMock(return_value=False)
            mock_svc_cls.return_value = mock_svc

            response = client.delete("/api/v1/history/nonexistent")
            assert response.status_code == 404

    def test_list_history_default_params_accepted(self, client):
        """Test history list with no params (uses defaults)."""
        mock_sessions = {"total": 0, "sessions": []}

        with patch("app.api.v1.history.HistoryService") as mock_svc_cls:
            mock_svc = MagicMock()
            mock_svc.get_sessions = AsyncMock(return_value=mock_sessions)
            mock_svc_cls.return_value = mock_svc

            response = client.get("/api/v1/history")
            assert response.status_code == 200
            assert response.json() == mock_sessions
