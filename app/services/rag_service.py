"""RAG Service - encapsulates embedding, retrieval, and generation logic."""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_ollama import OllamaEmbeddings, ChatOllama
import pinecone

from app.config import settings
from app.exceptions import (
    PineconeIndexEmptyError,
    OllamaServiceUnavailableError,
    EmbeddingError,
    RetrievalError,
    GenerationError,
)


@dataclass
class RAGQueryResult:
    """Result of a RAG query."""

    answer: str
    sources: List[Dict[str, Any]]


class PineconeVectorStore:
    """Custom Pinecone vector store compatible with SDK v8."""

    def __init__(
        self,
        embedding: OllamaEmbeddings,
        index: Any,
        text_key: str = "text"
    ) -> None:
        """Initialize the vector store."""
        self._embedding = embedding
        self._index = index
        self._text_key = text_key

    def similarity_search(
        self,
        query: str,
        k: int = 4,
        filter: Optional[Dict] = None,
        namespace: Optional[str] = None
    ) -> List[Document]:
        """Perform similarity search and return documents."""
        # Embed the query
        query_embedding = self._embedding.embed_query(query)

        # Search in Pinecone
        search_params = {
            "top_k": k,
            "vector": query_embedding,
            "include_metadata": True,
            "include_values": False
        }
        if filter:
            search_params["filter"] = filter
        if namespace:
            search_params["namespace"] = namespace

        results = self._index.query(**search_params)

        # Convert to documents
        documents = []
        for match in results.get("matches", []):
            text = match.get("metadata", {}).get(self._text_key, "")
            metadata = {k: v for k, v in match.get("metadata", {}).items() if k != self._text_key}
            documents.append(Document(page_content=text, metadata=metadata))

        return documents

    def as_retriever(self, search_kwargs: Dict[str, Any] = None):
        """Return a retriever interface."""
        return PineconeRetriever(vectorstore=self, search_kwargs=search_kwargs or {})


class PineconeRetriever:
    """Retriever wrapper for Pinecone vector store."""

    def __init__(self, vectorstore: PineconeVectorStore, search_kwargs: Dict[str, Any]) -> None:
        self._vectorstore = vectorstore
        self._search_kwargs = search_kwargs

    def invoke(self, query: str) -> List[Document]:
        k = self._search_kwargs.get("k", 4)
        return self._vectorstore.similarity_search(query, k=k)

    def __or__(self, other):
        """Support LangChain pipe operator."""
        from langchain_core.runnables import RunnableLambda
        return RunnableLambda(self.invoke) | other

    def __ror__(self, other):
        """Support reverse pipe operator."""
        from langchain_core.runnables import RunnableLambda
        return other | RunnableLambda(self.invoke)


class RAGService:
    """
    Service class for RAG (Retrieval-Augmented Generation) operations.
    
    Encapsulates embedding, retrieval, and generation logic in a single class
    that can be easily injected into FastAPI endpoints.
    """

    def __init__(self) -> None:
        """Initialize the RAG service with configuration from settings."""
        self._pc = None
        self._index = None
        self._embeddings: OllamaEmbeddings | None = None
        self._llm: ChatOllama | None = None
        self._vector_store: PineconeVectorStore | None = None
        self._chain = None
        self._initialized = False

    @property
    def is_initialized(self) -> bool:
        """Check if the service has been initialized."""
        return self._initialized

    def _initialize(self) -> None:
        """Initialize all RAG components."""
        if self._initialized:
            return

        # Initialize Pinecone
        try:
            self._pc = pinecone.Pinecone(api_key=settings.pinecone_api_key)
            self._index = self._pc.Index(settings.pinecone_index_name)
        except Exception as e:
            raise OllamaServiceUnavailableError(f"Failed to connect to Pinecone: {str(e)}")

        # Check if index is empty
        try:
            stats = self._index.describe_index_stats()
            if stats.get("total_vector_count", 0) == 0:
                raise PineconeIndexEmptyError()
        except Exception as e:
            raise RetrievalError(f"Failed to check index stats: {str(e)}")

        # Initialize embeddings with nomic-embed-text-v2-moe:latest
        try:
            self._embeddings = OllamaEmbeddings(
                model=settings.embedding_model,
                base_url=settings.ollama_base_url
            )
        except Exception as e:
            raise EmbeddingError(f"Failed to initialize embedding model: {str(e)}")

        # Initialize vector store
        try:
            self._vector_store = PineconeVectorStore(
                embedding=self._embeddings,
                index=self._index,
                text_key="text"
            )
        except Exception as e:
            raise RetrievalError(f"Failed to initialize vector store: {str(e)}")

        # Initialize LLM
        try:
            self._llm = ChatOllama(
                model=settings.llm_model,
                base_url=settings.ollama_base_url,
                temperature=0.0
            )
        except Exception as e:
            raise OllamaServiceUnavailableError(f"Failed to initialize LLM: {str(e)}")

        # Build RAG chain
        self._build_chain()
        self._initialized = True

    def _build_chain(self) -> None:
        """Build the RAG chain."""
        prompt = ChatPromptTemplate.from_template(
            "Answer the question based only on the following context:\n\n{context}\n\nQuestion: {question}"
        )

        retriever = self._vector_store.as_retriever(
            search_kwargs={"k": settings.retrieval_k}
        )

        def format_docs(docs: List[Document]) -> str:
            return "\n\n".join(doc.page_content for doc in docs)

        self._chain = (
            {"context": retriever | format_docs, "question": RunnablePassthrough()}
            | prompt
            | self._llm
            | StrOutputParser()
        )

    def query(self, question: str) -> RAGQueryResult:
        """
        Query the RAG system with a question.
        
        Args:
            question: The question to ask the RAG system.
            
        Returns:
            RAGQueryResult containing the answer and source documents.
            
        Raises:
            PineconeIndexEmptyError: If no documents are indexed.
            OllamaServiceUnavailableError: If Ollama service is unavailable.
            RetrievalError: If document retrieval fails.
            GenerationError: If response generation fails.
        """
        # Ensure initialization
        if not self._initialized:
            self._initialize()

        try:
            # Retrieve documents for sources
            retriever = self._vector_store.as_retriever(
                search_kwargs={"k": settings.retrieval_k}
            )
            retrieved_docs = retriever.invoke(question)

            # Generate response
            try:
                answer = self._chain.invoke(question)
            except Exception as e:
                raise GenerationError(f"Failed to generate response: {str(e)}")

            # Format sources
            sources = [
                {
                    "content": doc.page_content,
                    "metadata": doc.metadata
                }
                for doc in retrieved_docs
            ]

            return RAGQueryResult(answer=answer, sources=sources)

        except PineconeIndexEmptyError:
            raise
        except OllamaServiceUnavailableError:
            raise
        except RetrievalError:
            raise
        except GenerationError:
            raise
        except Exception as e:
            raise GenerationError(f"Unexpected error during query: {str(e)}")


# Singleton instance for dependency injection
rag_service = RAGService()