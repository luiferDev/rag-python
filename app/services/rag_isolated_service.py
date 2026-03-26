"""RAG Service with user isolation - encapsulates embedding, retrieval, and generation logic."""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional

from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_ollama import OllamaEmbeddings, ChatOllama
from langchain_text_splitters import RecursiveCharacterTextSplitter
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
        text_key: str = "text",
        namespace: Optional[str] = None
    ) -> None:
        """Initialize the vector store."""
        self._embedding = embedding
        self._index = index
        self._text_key = text_key
        self._namespace = namespace

    @property
    def namespace(self) -> Optional[str]:
        """Get the namespace for this vector store."""
        return self._namespace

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
        
        # Use provided namespace or default to instance namespace
        search_namespace = namespace or self._namespace
        if search_namespace:
            search_params["namespace"] = search_namespace
            
        if filter:
            search_params["filter"] = filter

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
        namespace = self._search_kwargs.get("namespace", self._vectorstore.namespace)
        return self._vectorstore.similarity_search(query, k=k, namespace=namespace)

    def __or__(self, other):
        """Support LangChain pipe operator."""
        from langchain_core.runnables import RunnableLambda
        return RunnableLambda(self.invoke) | other

    def __ror__(self, other):
        """Support reverse pipe operator."""
        from langchain_core.runnables import RunnableLambda
        return other | RunnableLambda(self.invoke)


class UserIsolatedRAGService:
    """
    RAG service with per-user namespace isolation.
    
    Each user has their own Pinecone namespace: user_{user_id}
    This ensures complete data isolation between users.
    """

    def __init__(self) -> None:
        """Initialize the RAG service with configuration from settings."""
        self._pc = None
        self._index = None
        self._embeddings: Optional[OllamaEmbeddings] = None
        self._llm: Optional[ChatOllama] = None

    def _initialize(self) -> None:
        """Initialize Pinecone and Ollama connections."""
        # Initialize Pinecone
        try:
            self._pc = pinecone.Pinecone(api_key=settings.pinecone_api_key)
            self._index = self._pc.Index(settings.pinecone_index_name)
        except Exception as e:
            raise OllamaServiceUnavailableError(f"Failed to connect to Pinecone: {str(e)}")

        # Initialize embeddings
        try:
            self._embeddings = OllamaEmbeddings(
                model=settings.embedding_model,
                base_url=settings.ollama_base_url
            )
        except Exception as e:
            raise EmbeddingError(f"Failed to initialize embedding model: {str(e)}")

        # Initialize LLM
        try:
            self._llm = ChatOllama(
                model=settings.llm_model,
                base_url=settings.ollama_base_url,
                temperature=0.0
            )
        except Exception as e:
            raise OllamaServiceUnavailableError(f"Failed to initialize LLM: {str(e)}")

    def get_vector_store(self, user_id: int) -> PineconeVectorStore:
        """
        Get a vector store for a specific user.
        
        Args:
            user_id: The user's ID for namespace isolation
            
        Returns:
            PineconeVectorStore configured with user's namespace
        """
        if not self._initialized:
            self._initialize()

        namespace = f"user_{user_id}"
        
        return PineconeVectorStore(
            embedding=self._embeddings,
            index=self._index,
            text_key="text",
            namespace=namespace
        )

    def query(
        self,
        question: str,
        user_id: int,
        k: Optional[int] = None
    ) -> RAGQueryResult:
        """
        Query the RAG system with user isolation.
        
        Args:
            question: The question to ask the RAG system.
            user_id: The user's ID for namespace isolation
            k: Number of documents to retrieve (default from settings)
            
        Returns:
            RAGQueryResult containing the answer and source documents.
            
        Raises:
            PineconeIndexEmptyError: If no documents are indexed for user.
            OllamaServiceUnavailableError: If Ollama service is unavailable.
            RetrievalError: If document retrieval fails.
            GenerationError: If response generation fails.
        """
        if not self._initialized:
            self._initialize()

        k = k or settings.retrieval_k
        namespace = f"user_{user_id}"

        try:
            # Get user's vector store
            vector_store = self.get_vector_store(user_id)
            retriever = vector_store.as_retriever(
                search_kwargs={"k": k, "namespace": namespace}
            )
            
            # Check if namespace has any vectors
            stats = self._index.describe_index_stats()
            namespace_stats = stats.get("namespaces", {}).get(namespace, {})
            
            if not namespace_stats or namespace_stats.get("vector_count", 0) == 0:
                raise PineconeIndexEmptyError(
                    f"No documents indexed for user. Please upload and process documents first."
                )

            # Retrieve documents
            retrieved_docs = retriever.invoke(question)
            
            if not retrieved_docs:
                raise PineconeIndexEmptyError(
                    f"No relevant documents found. Please index more documents."
                )

            # Build RAG chain
            prompt = ChatPromptTemplate.from_template(
                "Answer the question based only on the following context:\n\n{context}\n\nQuestion: {question}"
            )

            def format_docs(docs: List[Document]) -> str:
                return "\n\n".join(doc.page_content for doc in docs)

            chain = (
                {"context": retriever | format_docs, "question": RunnablePassthrough()}
                | prompt
                | self._llm
                | StrOutputParser()
            )

            # Generate response
            try:
                answer = chain.invoke(question)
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

    def add_document(
        self,
        user_id: int,
        content: str,
        metadata: Optional[Dict[str, Any]] = None,
        chunk_size: int = 1000,
        chunk_overlap: int = 200
    ) -> Dict[str, Any]:
        """
        Add a document to the user's namespace.
        
        Args:
            user_id: The user's ID for namespace isolation
            content: The text content to add
            metadata: Optional metadata to include with each chunk
            chunk_size: Size of text chunks
            chunk_overlap: Overlap between chunks
            
        Returns:
            Dict with chunks_created and vectors_stored counts
        """
        if not self._initialized:
            self._initialize()

        namespace = f"user_{user_id}"

        # Split text into chunks
        text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            add_start_index=True
        )
        
        chunks = text_splitter.split_text(content)
        chunks_created = len(chunks)

        # Create embeddings and store in Pinecone
        vectors = []
        for i, chunk in enumerate(chunks):
            embedding = self._embeddings.embed_query(chunk)
            chunk_metadata = {
                "text": chunk,
                "chunk_index": i,
                **(metadata or {})
            }
            vectors.append({
                "id": f"chunk_{i}",
                "values": embedding,
                "metadata": chunk_metadata
            })

        # Upsert to user's namespace
        self._index.upsert(
            vectors=vectors,
            namespace=namespace
        )

        return {
            "chunks_created": chunks_created,
            "vectors_stored": len(vectors),
            "namespace": namespace
        }

    def delete_user_namespace(self, user_id: int) -> bool:
        """
        Delete all vectors in a user's namespace.
        
        Args:
            user_id: The user's ID whose namespace to delete
            
        Returns:
            True if successful
        """
        if not self._initialized:
            self._initialize()

        namespace = f"user_{user_id}"
        
        # Delete all vectors in namespace
        self._index.delete(delete_all=True, namespace=namespace)
        
        return True

    def get_namespace_stats(self, user_id: int) -> Dict[str, Any]:
        """
        Get statistics for a user's namespace.
        
        Args:
            user_id: The user's ID
            
        Returns:
            Dict with namespace statistics
        """
        if not self._initialized:
            self._initialize()

        namespace = f"user_{user_id}"
        
        stats = self._index.describe_index_stats()
        namespace_stats = stats.get("namespaces", {}).get(namespace, {})
        
        return {
            "namespace": namespace,
            "vector_count": namespace_stats.get("vector_count", 0),
            "dimension": namespace_stats.get("dimension")
        }

    @property
    def _initialized(self) -> bool:
        """Check if the service has been initialized."""
        return self._pc is not None and self._index is not None


# Singleton instance for dependency injection
user_isolated_rag_service = UserIsolatedRAGService()
