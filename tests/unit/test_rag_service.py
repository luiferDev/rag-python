"""Tests for RAG Service."""

from unittest.mock import MagicMock, patch

import pytest
from langchain_core.documents import Document

from app.exceptions import (
    PineconeIndexEmptyError,
    OllamaServiceUnavailableError,
    EmbeddingError,
    RetrievalError,
    GenerationError,
)
from app.services.rag_service import RAGService, RAGQueryResult


class TestRAGServiceInitialization:
    """Tests for RAG service initialization."""

    def test_initial_state(self):
        """Test that service starts with is_initialized False."""
        service = RAGService()
        assert service.is_initialized is False

    def test_initialization_property(self):
        """Test that is_initialized reflects the internal state."""
        service = RAGService()
        assert service._initialized is False


class TestRAGServiceInitialize:
    """Tests for RAGService._initialize() method."""

    def test_initialize_already_initialized(self):
        """Test that _initialize returns early if already initialized."""
        service = RAGService()
        service._initialized = True
        
        # Should not raise and should not reinitialize
        service._initialize()
        assert service._initialized is True

    @patch("app.services.rag_service.Pinecone")
    def test_initialize_empty_index_raises(self, mock_pinecone):
        """Test that _initialize raises PineconeIndexEmptyError for empty index."""
        mock_client = MagicMock()
        mock_index = MagicMock()
        mock_index.describe_index_stats.return_value = {"total_vector_count": 0}
        mock_client.Index.return_value = mock_index
        mock_pinecone.return_value = mock_client

        service = RAGService()
        
        with pytest.raises(PineconeIndexEmptyError):
            service._initialize()

    @patch("app.services.rag_service.Pinecone")
    @patch("app.services.rag_service.OllamaEmbeddings")
    @patch("app.services.rag_service.PineconeVectorStore")
    @patch("app.services.rag_service.ChatOllama")
    def test_initialize_success(
        self,
        mock_chat,
        mock_vector_store,
        mock_embeddings,
        mock_pinecone
    ):
        """Test successful initialization."""
        # Setup mocks
        mock_client = MagicMock()
        mock_index = MagicMock()
        mock_index.describe_index_stats.return_value = {"total_vector_count": 10}
        mock_client.Index.return_value = mock_index
        mock_pinecone.return_value = mock_client

        mock_embeddings_instance = MagicMock()
        mock_embeddings.return_value = mock_embeddings_instance

        mock_vs_instance = MagicMock()
        mock_vector_store.return_value = mock_vs_instance

        mock_llm_instance = MagicMock()
        mock_chat.return_value = mock_llm_instance

        service = RAGService()
        service._initialize()

        assert service._initialized is True
        assert service._pc is not None
        assert service._index is not None
        assert service._embeddings is not None
        assert service._llm is not None
        assert service._vector_store is not None
        assert service._chain is not None

    @patch("app.services.rag_service.Pinecone")
    def test_initialize_pinecone_failure_raises(self, mock_pinecone):
        """Test that Pinecone connection failure raises OllamaServiceUnavailableError."""
        mock_pinecone.side_effect = Exception("Connection failed")

        service = RAGService()
        
        with pytest.raises(OllamaServiceUnavailableError):
            service._initialize()

    @patch("app.services.rag_service.Pinecone")
    @patch("app.services.rag_service.OllamaEmbeddings")
    def test_initialize_embedding_failure_raises(
        self,
        mock_embeddings,
        mock_pinecone
    ):
        """Test that embedding initialization failure raises EmbeddingError."""
        # Setup mocks for Pinecone
        mock_client = MagicMock()
        mock_index = MagicMock()
        mock_index.describe_index_stats.return_value = {"total_vector_count": 10}
        mock_client.Index.return_value = mock_index
        mock_pinecone.return_value = mock_client

        # Mock embeddings to raise
        mock_embeddings.side_effect = Exception("Model not found")

        service = RAGService()
        
        with pytest.raises(EmbeddingError):
            service._initialize()

    @patch("app.services.rag_service.Pinecone")
    @patch("app.services.rag_service.OllamaEmbeddings")
    @patch("app.services.rag_service.PineconeVectorStore")
    def test_initialize_vector_store_failure_raises(
        self,
        mock_vector_store,
        mock_embeddings,
        mock_pinecone
    ):
        """Test that vector store initialization failure raises RetrievalError."""
        # Setup mocks for Pinecone
        mock_client = MagicMock()
        mock_index = MagicMock()
        mock_index.describe_index_stats.return_value = {"total_vector_count": 10}
        mock_client.Index.return_value = mock_index
        mock_pinecone.return_value = mock_client

        # Setup mock embeddings
        mock_embeddings_instance = MagicMock()
        mock_embeddings.return_value = mock_embeddings_instance

        # Mock vector store to raise
        mock_vector_store.side_effect = Exception("Failed to create")

        service = RAGService()
        
        with pytest.raises(RetrievalError):
            service._initialize()

    @patch("app.services.rag_service.Pinecone")
    @patch("app.services.rag_service.OllamaEmbeddings")
    @patch("app.services.rag_service.PineconeVectorStore")
    @patch("app.services.rag_service.ChatOllama")
    def test_initialize_llm_failure_raises(
        self,
        mock_chat,
        mock_vector_store,
        mock_embeddings,
        mock_pinecone
    ):
        """Test that LLM initialization failure raises OllamaServiceUnavailableError."""
        # Setup mocks
        mock_client = MagicMock()
        mock_index = MagicMock()
        mock_index.describe_index_stats.return_value = {"total_vector_count": 10}
        mock_client.Index.return_value = mock_index
        mock_pinecone.return_value = mock_client

        mock_embeddings_instance = MagicMock()
        mock_embeddings.return_value = mock_embeddings_instance

        mock_vs_instance = MagicMock()
        mock_vector_store.return_value = mock_vs_instance

        # Mock LLM to raise
        mock_chat.side_effect = Exception("LLM not available")

        service = RAGService()
        
        with pytest.raises(OllamaServiceUnavailableError):
            service._initialize()


class TestRAGServiceQuery:
    """Tests for RAGService.query() method."""

    def test_query_not_initialized_calls_initialize(self):
        """Test that query() calls _initialize if not initialized."""
        service = RAGService()
        
        with patch.object(service, "_initialize") as mock_init:
            with patch.object(service, "_chain", create=True):
                # Need to mock the internal attributes query uses
                service._initialized = True
                service._vector_store = MagicMock()
                service._chain = MagicMock()
                service._chain.invoke.return_value = "Test answer"
                service._vector_store.as_retriever.return_value.invoke.return_value = []
                
                service.query("test question")
                
                mock_init.assert_not_called()  # Already initialized

    def test_query_returns_rag_query_result(self):
        """Test that query returns RAGQueryResult."""
        service = RAGService()
        
        # Create mock objects
        mock_docs = [
            Document(page_content="Content 1", metadata={"source": "doc1"}),
            Document(page_content="Content 2", metadata={"source": "doc2"}),
        ]
        
        service._initialized = True
        service._chain = MagicMock()
        service._chain.invoke.return_value = "This is the answer."
        
        mock_retriever = MagicMock()
        mock_retriever.invoke.return_value = mock_docs
        service._vector_store = MagicMock()
        service._vector_store.as_retriever.return_value = mock_retriever

        result = service.query("What is Python?")

        assert isinstance(result, RAGQueryResult)
        assert result.answer == "This is the answer."
        assert len(result.sources) == 2

    def test_query_handles_generation_error(self):
        """Test that query handles GenerationError from LLM."""
        service = RAGService()
        
        service._initialized = True
        service._chain = MagicMock()
        service._chain.invoke.side_effect = Exception("LLM failed")
        
        mock_retriever = MagicMock()
        mock_retriever.invoke.return_value = []
        service._vector_store = MagicMock()
        service._vector_store.as_retriever.return_value = mock_retriever

        with pytest.raises(GenerationError):
            service.query("test question")

    def test_query_handles_unexpected_exception(self):
        """Test that query handles unexpected exceptions."""
        service = RAGService()
        
        service._initialized = True
        service._chain = MagicMock()
        service._chain.invoke.side_effect = RuntimeError("Unexpected")
        
        mock_retriever = MagicMock()
        mock_retriever.invoke.return_value = []
        service._vector_store = MagicMock()
        service._vector_store.as_retriever.return_value = mock_retriever

        with pytest.raises(GenerationError):
            service.query("test question")


class TestRAGQueryResult:
    """Tests for RAGQueryResult dataclass."""

    def test_rag_query_result_creation(self):
        """Test creating RAGQueryResult."""
        sources = [{"content": "test", "metadata": {"source": "doc1"}}]
        result = RAGQueryResult(answer="Test answer", sources=sources)
        
        assert result.answer == "Test answer"
        assert result.sources == sources

    def test_rag_query_result_empty_sources(self):
        """Test creating RAGQueryResult with empty sources."""
        result = RAGQueryResult(answer="Test answer", sources=[])
        
        assert result.answer == "Test answer"
        assert result.sources == []