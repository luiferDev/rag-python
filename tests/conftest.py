"""Shared pytest fixtures for RAG Python tests."""

from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from app.config import Settings
from app.services.rag_service import RAGService


@pytest.fixture
def mock_settings() -> Settings:
    """Create mock settings with test values."""
    with patch("app.config.Settings") as mock:
        mock_settings = MagicMock(spec=Settings)
        mock_settings.pinecone_api_key = "test-api-key"
        mock_settings.ollama_base_url = "http://localhost:11434"
        mock_settings.embedding_model = "nomic-embed-text-v2-moe:latest"
        mock_settings.llm_model = "llama3.2:1b"
        mock_settings.pinecone_index_name = "test-index"
        mock_settings.retrieval_k = 2
        mock_settings.chunk_size = 1000
        mock_settings.chunk_overlap = 200
        return mock_settings


@pytest.fixture
def mock_pinecone_client():
    """Create a mock Pinecone client."""
    mock_client = MagicMock()
    mock_index = MagicMock()
    
    # Default: index has documents
    mock_index.describe_index_stats.return_value = {"total_vector_count": 10}
    mock_client.Index.return_value = mock_index
    
    return mock_client


@pytest.fixture
def mock_pinecone_empty():
    """Create a mock Pinecone client with empty index."""
    mock_client = MagicMock()
    mock_index = MagicMock()
    
    # Empty index
    mock_index.describe_index_stats.return_value = {"total_vector_count": 0}
    mock_client.Index.return_value = mock_index
    
    return mock_client


@pytest.fixture
def mock_ollama_embeddings():
    """Create a mock Ollama embeddings."""
    mock_embeddings = MagicMock()
    mock_embeddings.embed_query.return_value = [0.1] * 768  # Mock embedding vector
    return mock_embeddings


@pytest.fixture
def mock_ollama_llm():
    """Create a mock Ollama LLM."""
    mock_llm = MagicMock()
    mock_llm.invoke.return_value = MagicMock(content="This is a test response.")
    return mock_llm


@pytest.fixture
def mock_vector_store():
    """Create a mock vector store."""
    from langchain_core.documents import Document
    
    mock_store = MagicMock()
    mock_retriever = MagicMock()
    
    # Return mock documents
    mock_docs = [
        Document(page_content="Test document 1", metadata={"source": "test1"}),
        Document(page_content="Test document 2", metadata={"source": "test2"}),
    ]
    mock_retriever.invoke.return_value = mock_docs
    mock_store.as_retriever.return_value = mock_retriever
    
    return mock_store


@pytest.fixture
def mock_rag_service(
    mock_pinecone_client,
    mock_ollama_embeddings,
    mock_ollama_llm,
    mock_vector_store
):
    """Create a fully mocked RAG service."""
    service = RAGService()
    
    # Mock internal components
    service._pc = mock_pinecone_client
    service._index = mock_pinecone_client.Index.return_value
    service._embeddings = mock_ollama_embeddings
    service._llm = mock_ollama_llm
    service._vector_store = mock_vector_store
    service._chain = MagicMock()
    service._chain.invoke.return_value = "This is a test response."
    service._initialized = True
    
    return service


@pytest.fixture
def test_client() -> TestClient:
    """Create a FastAPI test client."""
    from app.app import app
    return TestClient(app)


@pytest.fixture
def sample_documents():
    """Create sample documents for testing."""
    from langchain_core.documents import Document
    
    return [
        Document(
            page_content="Python is a high-level programming language.",
            metadata={"source": "doc1", "index": 0}
        ),
        Document(
            page_content="FastAPI is a modern web framework for building APIs.",
            metadata={"source": "doc2", "index": 1}
        ),
    ]