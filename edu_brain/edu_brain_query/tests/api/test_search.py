import pytest
from unittest.mock import patch, AsyncMock
from fastapi.testclient import TestClient


@pytest.fixture
def test_app():
    from app.main import create_app
    app = create_app()
    return app


@pytest.fixture
def client(test_app):
    return TestClient(test_app)


class TestCourseSearch:
    def test_search_courses_missing_query(self, client):
        """Test that missing required 'query' field returns 422."""
        response = client.post("/api/v1/search/courses", json={
            "top_k": 10,
        })
        assert response.status_code == 422

    def test_search_courses_invalid_top_k(self, client):
        """Test that invalid top_k type returns 422."""
        response = client.post("/api/v1/search/courses", json={
            "query": "Python",
            "top_k": "invalid",
        })
        assert response.status_code == 422

    def test_search_courses_valid_request_accepted(self, client):
        """Test that a valid request schema is accepted (not 422)."""
        response = client.post("/api/v1/search/courses", json={
            "query": "Python programming",
        })
        assert response.status_code != 422

    def test_search_courses_with_all_params_accepted(self, client):
        """Test course search with all params passes validation."""
        response = client.post("/api/v1/search/courses", json={
            "query": "Python",
            "top_k": 5,
            "threshold": 0.7,
        })
        assert response.status_code != 422


class TestDocSearch:
    def test_search_documents_missing_query(self, client):
        """Test that missing query returns 422."""
        response = client.post("/api/v1/search/documents", json={
            "course_id": 1,
        })
        assert response.status_code == 422

    def test_search_documents_valid_request_accepted(self, client):
        """Test valid doc search request."""
        response = client.post("/api/v1/search/documents", json={
            "query": "RAG architecture",
        })
        assert response.status_code != 422

    def test_search_documents_with_filters_accepted(self, client):
        """Test doc search with filters passes validation."""
        response = client.post("/api/v1/search/documents", json={
            "query": "RAG",
            "course_id": 1,
            "content_type": "pdf",
            "top_k": 5,
        })
        assert response.status_code != 422


class TestQuestionSearch:
    def test_search_questions_missing_query(self, client):
        """Test that missing query returns 422."""
        response = client.post("/api/v1/search/questions", json={
            "question_type": "single_choice",
        })
        assert response.status_code == 422

    def test_search_questions_invalid_difficulty(self, client):
        """Test that invalid difficulty type returns 422."""
        response = client.post("/api/v1/search/questions", json={
            "query": "微积分",
            "difficulty": "hard",
        })
        assert response.status_code == 422

    def test_search_questions_valid_request_accepted(self, client):
        """Test valid question search request."""
        response = client.post("/api/v1/search/questions", json={
            "query": "微积分",
        })
        assert response.status_code != 422

    def test_search_questions_with_all_filters_accepted(self, client):
        """Test question search with all optional filters passes validation."""
        response = client.post("/api/v1/search/questions", json={
            "query": "函数",
            "course_id": 1,
            "question_type": "single_choice",
            "difficulty": 3,
            "question_bank_name": "期末考试",
            "top_k": 20,
            "threshold": 0.6,
        })
        assert response.status_code != 422
