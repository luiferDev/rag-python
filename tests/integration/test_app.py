"""Integration tests for FastAPI endpoints."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.app import app
from app.exceptions import (
    PineconeIndexEmptyError,
    OllamaServiceUnavailableError,
    EmbeddingError,
    RetrievalError,
    GenerationError,
)


@pytest.fixture
def client():
    """Create a test client."""
    return TestClient(app)


class TestHealthEndpoint:
    """Tests for GET / endpoint."""

    def test_root_returns_200(self, client):
        """Test that health endpoint returns 200."""
        response = client.get("/")
        assert response.status_code == 200

    def test_root_returns_correct_structure(self, client):
        """Test that health endpoint returns correct JSON structure."""
        response = client.get("/")
        data = response.json()
        
        assert "message" in data
        assert "version" in data
        assert "embedding_model" in data
        assert "llm_model" in data

    def test_root_returns_expected_values(self, client):
        """Test that health endpoint returns expected values."""
        response = client.get("/")
        data = response.json()
        
        assert data["message"] == "RAG Python API is running"
        assert data["version"] == "1.0.0"
        assert "nomic-embed-text-v2-moe" in data["embedding_model"]
        assert "llama3.2" in data["llm_model"]


class TestQueryEndpoint:
    """Tests for POST /query endpoint."""

    def test_query_returns_200_on_success(self, client):
        """Test that query returns 200 on successful RAG query."""
        with patch("app.app.get_rag_service") as mock_get_service:
            mock_service = MagicMock()
            mock_service.query.return_value = MagicMock(
                answer="Test answer",
                sources=[{"content": "doc1", "metadata": {"source": "test"}}]
            )
            mock_get_service.return_value = mock_service

            response = client.post("/query", json={"question": "What is Python?"})
            
            assert response.status_code == 200

    def test_query_returns_answer_and_sources(self, client):
        """Test that query returns answer and sources."""
        with patch("app.app.get_rag_service") as mock_get_service:
            mock_service = MagicMock()
            mock_service.query.return_value = MagicMock(
                answer="Python is a programming language.",
                sources=[
                    {"content": "Python is a language", "metadata": {"source": "doc1"}}
                ]
            )
            mock_get_service.return_value = mock_service

            response = client.post("/query", json={"question": "What is Python?"})
            data = response.json()
            
            assert "answer" in data
            assert "sources" in data
            assert data["answer"] == "Python is a programming language."
            assert len(data["sources"]) == 1

    def test_query_missing_question_returns_422(self, client):
        """Test that missing question returns 422 validation error."""
        response = client.post("/query", json={})
        assert response.status_code == 422

    def test_query_empty_question_returns_422(self, client):
        """Test that empty question returns 422 validation error."""
        response = client.post("/query", json={"question": ""})
        assert response.status_code == 422

    def test_query_index_empty_returns_404(self, client):
        """Test that INDEX_EMPTY returns 404."""
        with patch("app.app.get_rag_service") as mock_get_service:
            mock_service = MagicMock()
            mock_service.query.side_effect = PineconeIndexEmptyError()
            mock_get_service.return_value = mock_service

            response = client.post("/query", json={"question": "test?"})
            
            assert response.status_code == 404
            data = response.json()
            assert data["detail"]["error"] == "INDEX_EMPTY"

    def test_query_ollama_unavailable_returns_503(self, client):
        """Test that OLLAMA_UNAVAILABLE returns 503."""
        with patch("app.app.get_rag_service") as mock_get_service:
            mock_service = MagicMock()
            mock_service.query.side_effect = OllamaServiceUnavailableError()
            mock_get_service.return_value = mock_service

            response = client.post("/query", json={"question": "test?"})
            
            assert response.status_code == 503
            data = response.json()
            assert data["detail"]["error"] == "OLLAMA_UNAVAILABLE"

    def test_query_embedding_error_returns_500(self, client):
        """Test that EMBEDDING_ERROR returns 500."""
        with patch("app.app.get_rag_service") as mock_get_service:
            mock_service = MagicMock()
            mock_service.query.side_effect = EmbeddingError()
            mock_get_service.return_value = mock_service

            response = client.post("/query", json={"question": "test?"})
            
            assert response.status_code == 500
            data = response.json()
            assert data["detail"]["error"] == "EMBEDDING_ERROR"

    def test_query_retrieval_error_returns_500(self, client):
        """Test that RETRIEVAL_ERROR returns 500."""
        with patch("app.app.get_rag_service") as mock_get_service:
            mock_service = MagicMock()
            mock_service.query.side_effect = RetrievalError()
            mock_get_service.return_value = mock_service

            response = client.post("/query", json={"question": "test?"})
            
            assert response.status_code == 500
            data = response.json()
            assert data["detail"]["error"] == "RETRIEVAL_ERROR"

    def test_query_generation_error_returns_500(self, client):
        """Test that GENERATION_ERROR returns 500."""
        with patch("app.app.get_rag_service") as mock_get_service:
            mock_service = MagicMock()
            mock_service.query.side_effect = GenerationError()
            mock_get_service.return_value = mock_service

            response = client.post("/query", json={"question": "test?"})
            
            assert response.status_code == 500
            data = response.json()
            assert data["detail"]["error"] == "GENERATION_ERROR"


class TestExceptionHandlers:
    """Tests for custom exception handlers."""

    def test_pinecone_empty_handler(self, client):
        """Test that PineconeIndexEmptyError is handled correctly."""
        with patch("app.app.get_rag_service") as mock_get_service:
            mock_service = MagicMock()
            mock_service.query.side_effect = PineconeIndexEmptyError()
            mock_get_service.return_value = mock_service

            response = client.post("/query", json={"question": "test"})
            
            assert response.status_code == 404
            data = response.json()
            assert "error" in data
            assert "message" in data

    def test_ollama_unavailable_handler(self, client):
        """Test that OllamaServiceUnavailableError is handled correctly."""
        with patch("app.app.get_rag_service") as mock_get_service:
            mock_service = MagicMock()
            mock_service.query.side_effect = OllamaServiceUnavailableError()
            mock_get_service.return_value = mock_service

            response = client.post("/query", json={"question": "test"})
            
            assert response.status_code == 503
            data = response.json()
            assert "error" in data
            assert "message" in data