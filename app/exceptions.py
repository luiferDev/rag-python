"""Custom exceptions for RAG operations."""


class RAGException(Exception):
    """Base exception for RAG-related errors."""

    pass


class PineconeIndexEmptyError(RAGException):
    """Raised when the Pinecone index contains no documents."""

    def __init__(self, message: str = "No documents are indexed. Please add documents to the vector store first."):
        self.message = message
        super().__init__(self.message)


class OllamaServiceUnavailableError(RAGException):
    """Raised when Ollama service is unavailable or cannot be reached."""

    def __init__(self, message: str = "Ollama service is unavailable. Please ensure Ollama is running."):
        self.message = message
        super().__init__(self.message)


class EmbeddingError(RAGException):
    """Raised when embedding generation fails."""

    def __init__(self, message: str = "Failed to generate embeddings."):
        self.message = message
        super().__init__(self.message)


class RetrievalError(RAGException):
    """Raised when document retrieval fails."""

    def __init__(self, message: str = "Failed to retrieve documents from vector store."):
        self.message = message
        super().__init__(self.message)


class GenerationError(RAGException):
    """Raised when LLM response generation fails."""

    def __init__(self, message: str = "Failed to generate response from LLM."):
        self.message = message
        super().__init__(self.message)
