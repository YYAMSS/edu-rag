import pytest
from unittest.mock import patch, MagicMock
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
    def test_search_courses_missing_auth(self, client):
        response = client.post("/api/v1/search/courses", json={
            "keyword": "Python",
        })
        assert response.status_code == 401

    def test_search_courses_invalid_params(self, client):
        response = client.post("/api/v1/search/courses", json={
            "keyword": "",
        })
        assert response.status_code == 401  # auth check first


class TestDocSearch:
    def test_search_documents_missing_auth(self, client):
        response = client.post("/api/v1/search/documents", json={
            "query": "RAG",
        })
        assert response.status_code == 401

    def test_search_documents_with_filters(self, client):
        response = client.post("/api/v1/search/documents", json={
            "query": "RAG",
            "filters": {"course_id": 1},
            "top_k": 5,
        })
        assert response.status_code == 401  # auth required


class TestQuestionSearch:
    def test_search_questions_missing_auth(self, client):
        response = client.post("/api/v1/search/questions", json={
            "keyword": "函数",
        })
        assert response.status_code == 401

    def test_search_questions_with_filters(self, client):
        response = client.post("/api/v1/search/questions", json={
            "keyword": "函数",
            "question_type": "single_choice",
            "page": 1,
            "page_size": 10,
        })
        assert response.status_code == 401  # auth required
