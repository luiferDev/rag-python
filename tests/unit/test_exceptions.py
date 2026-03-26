"""Tests for custom exceptions."""

import pytest

from app.exceptions import (
    RAGException,
    PineconeIndexEmptyError,
    OllamaServiceUnavailableError,
    EmbeddingError,
    RetrievalError,
    GenerationError,
)


class TestExceptionHierarchy:
    """Tests for exception hierarchy."""

    def test_rag_exception_base(self):
        """Test that RAGException is the base exception."""
        assert issubclass(PineconeIndexEmptyError, RAGException)
        assert issubclass(OllamaServiceUnavailableError, RAGException)
        assert issubclass(EmbeddingError, RAGException)
        assert issubclass(RetrievalError, RAGException)
        assert issubclass(GenerationError, RAGException)

    def test_all_exceptions_inherit_from_exception(self):
        """Test that all custom exceptions inherit from Exception."""
        assert issubclass(RAGException, Exception)
        assert issubclass(PineconeIndexEmptyError, Exception)
        assert issubclass(OllamaServiceUnavailableError, Exception)
        assert issubclass(EmbeddingError, Exception)
        assert issubclass(RetrievalError, Exception)
        assert issubclass(GenerationError, Exception)


class TestPineconeIndexEmptyError:
    """Tests for PineconeIndexEmptyError."""

    def test_default_message(self):
        """Test default error message."""
        exc = PineconeIndexEmptyError()
        assert "No documents are indexed" in str(exc)
        assert exc.message == "No documents are indexed. Please add documents to the vector store first."

    def test_custom_message(self):
        """Test custom error message."""
        exc = PineconeIndexEmptyError(message="Custom message")
        assert str(exc) == "Custom message"
        assert exc.message == "Custom message"

    def test_str_representation(self):
        """Test string representation."""
        exc = PineconeIndexEmptyError()
        assert str(exc) == exc.message


class TestOllamaServiceUnavailableError:
    """Tests for OllamaServiceUnavailableError."""

    def test_default_message(self):
        """Test default error message."""
        exc = OllamaServiceUnavailableError()
        assert "Ollama service is unavailable" in str(exc)
        assert exc.message == "Ollama service is unavailable. Please ensure Ollama is running."

    def test_custom_message(self):
        """Test custom error message."""
        exc = OllamaServiceUnavailableError(message="Connection refused")
        assert str(exc) == "Connection refused"
        assert exc.message == "Connection refused"

    def test_str_representation(self):
        """Test string representation."""
        exc = OllamaServiceUnavailableError()
        assert str(exc) == exc.message


class TestEmbeddingError:
    """Tests for EmbeddingError."""

    def test_default_message(self):
        """Test default error message."""
        exc = EmbeddingError()
        assert "Failed to generate embeddings" in str(exc)
        assert exc.message == "Failed to generate embeddings."

    def test_custom_message(self):
        """Test custom error message."""
        exc = EmbeddingError(message="Model not found")
        assert str(exc) == "Model not found"
        assert exc.message == "Model not found"

    def test_str_representation(self):
        """Test string representation."""
        exc = EmbeddingError()
        assert str(exc) == exc.message


class TestRetrievalError:
    """Tests for RetrievalError."""

    def test_default_message(self):
        """Test default error message."""
        exc = RetrievalError()
        assert "Failed to retrieve documents" in str(exc)
        assert exc.message == "Failed to retrieve documents from vector store."

    def test_custom_message(self):
        """Test custom error message."""
        exc = RetrievalError(message="Index not found")
        assert str(exc) == "Index not found"
        assert exc.message == "Index not found"

    def test_str_representation(self):
        """Test string representation."""
        exc = RetrievalError()
        assert str(exc) == exc.message


class TestGenerationError:
    """Tests for GenerationError."""

    def test_default_message(self):
        """Test default error message."""
        exc = GenerationError()
        assert "Failed to generate response" in str(exc)
        assert exc.message == "Failed to generate response from LLM."

    def test_custom_message(self):
        """Test custom error message."""
        exc = GenerationError(message="Timeout during generation")
        assert str(exc) == "Timeout during generation"
        assert exc.message == "Timeout during generation"

    def test_str_representation(self):
        """Test string representation."""
        exc = GenerationError()
        assert str(exc) == exc.message


class TestRAGException:
    """Tests for base RAGException."""

    def test_can_be_raised(self):
        """Test that RAGException can be raised and caught."""
        with pytest.raises(RAGException):
            raise RAGException("Test error")

    def test_can_catch_as_rag_exception(self):
        """Test that derived exceptions can be caught as RAGException."""
        with pytest.raises(RAGException):
            raise GenerationError("Test error")