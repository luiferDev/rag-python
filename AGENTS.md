# AGENTS.md - RAG Python Project

## Project Overview
This is a Retrieval-Augmented Generation (RAG) Python project that demonstrates:
- FastAPI web application with RAG capabilities
- LangChain integration with Ollama local LLM
- Pinecone vector database for document retrieval
- Document processing and semantic search

## Build/Lint/Test Commands

### Development Environment Setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Install Ollama (if not installed)
./install_ollama.sh

# Start Ollama server
ollama serve
```

### Running the Application
```bash
# Start FastAPI server with auto-reload
python main.py

# Or run with uvicorn directly
uvicorn app.app:app --host 0.0.0.0 --port 8000 --reload
```

### Testing Individual Components
```bash
# Test RAG application (document processing + query)
cd RAG && python rag-app.py

# Test simple RAG with web content
cd RAG && python rag-simple.py

# Test FastAPI endpoints
curl http://localhost:8000/
```

### Code Quality Tools
```bash
# Format code (install black if needed)
pip install black
black .

# Lint code (install flake8 if needed)
pip install flake8
flake8 .

# Type checking (install mypy if needed)
pip install mypy
mypy .
```

## Code Style Guidelines

### Import Organization
```python
# Standard library imports first
import os
import sys
from typing import List, Dict, Optional

# Third-party imports second
from fastapi import FastAPI, HTTPException
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_ollama import OllamaEmbeddings, ChatOllama

# Local imports last (if any)
from app.services import VectorService
```

### Naming Conventions
- **Variables**: snake_case (`user_name`, `document_count`)
- **Functions**: snake_case (`process_document`, `search_vectors`)
- **Classes**: PascalCase (`DocumentProcessor`, `VectorStore`)
- **Constants**: UPPER_SNAKE_CASE (`MAX_RETRIES`, `DEFAULT_MODEL`)
- **Private methods**: single underscore prefix (`_internal_method`)

### Type Hints
```python
from typing import List, Dict, Optional, Union

def process_documents(docs: List[Document]) -> Dict[str, int]:
    """Process documents and return statistics."""
    return {"total": len(docs), "processed": len(docs)}

def search_vectors(query: str, k: int = 5) -> List[Document]:
    """Search for similar documents."""
    # implementation
```

### Error Handling
```python
from fastapi import HTTPException
from langchain_core.exceptions import LangChainError

def handle_rag_query(query: str) -> str:
    try:
        # RAG processing logic
        result = semantic_rag_chain.invoke(query)
        return result
    except LangChainError as e:
        raise HTTPException(status_code=500, detail=f"RAG processing failed: {str(e)}")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Unexpected error: {str(e)}")
```

### Documentation and Comments
```python
class DocumentProcessor:
    """
    Processes and splits documents for RAG applications.
    
    Handles text splitting, chunking, and preparation for vector storage.
    """
    
    def __init__(self, chunk_size: int = 1000, chunk_overlap: int = 200):
        """
        Initialize document processor.
        
        Args:
            chunk_size: Maximum size of text chunks
            chunk_overlap: Overlap between consecutive chunks
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            add_start_index=True
        )
```

### Vector Store Configuration
```python
# Pinecone vector store setup
def setup_vector_store() -> PineconeVectorStore:
    """Initialize Pinecone vector store with embeddings."""
    embeddings = OllamaEmbeddings(
        model="snowflake-arctic-embed:latest",
        base_url="http://localhost:11434"
    )
    
    pc = Pinecone(api_key=os.getenv("PINECONE_API_KEY"))
    index_name = "rag-index"
    index = pc.Index(index_name)
    
    return PineconeVectorStore(embedding=embeddings, index=index)
```

### FastAPI Endpoint Patterns
```python
@app.get("/health")
async def health_check() -> Dict[str, str]:
    """Health check endpoint."""
    return {"status": "healthy"}

@app.post("/query")
async def rag_query(request: QueryRequest) -> QueryResponse:
    """
    Process RAG query and return response.
    
    Args:
        request: Query containing question and optional context
        
    Returns:
        QueryResponse with answer and sources
    """
    # Implementation
```

### Environment Variables
```python
# Required environment variables
PINECONE_API_KEY="your-pinecone-api-key"
OLLAMA_BASE_URL="http://localhost:11434"

# Optional environment variables
MODEL_NAME="llama3.2:1b"
EMBEDDING_MODEL="snowflake-arctic-embed:latest"
CHUNK_SIZE="1000"
CHUNK_OVERLAP="200"
```

### Code Organization
```
rag-python/
├── app/
│   └── app.py              # FastAPI application
├── RAG/
│   ├── rag-app.py         # Main RAG application
│   ├── rag-simple.py      # Simple RAG example
│   └── garden-cities.txt  # Sample document
├── main.py                # Application entry point
├── requirements.txt       # Dependencies
├── .env                  # Environment variables
└── AGENTS.md             # This file
```

### Best Practices
1. **Modularity**: Keep code modular and reusable
2. **Error Handling**: Handle exceptions gracefully with appropriate HTTP status codes
3. **Type Safety**: Use type hints throughout the codebase
4. **Environment Variables**: Use `.env` for configuration, never hardcode secrets
5. **Testing**: Write unit tests for individual components
6. **Documentation**: Document classes, functions, and complex logic
7. **Performance**: Consider memory usage when processing large documents
8. **Security**: Validate user input and sanitize data appropriately

### Development Workflow
1. Make changes in feature branches
2. Run tests before merging
3. Update documentation when changing APIs
4. Follow the established patterns and conventions
5. Keep dependencies up to date