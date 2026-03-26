"""Tests for application configuration."""

import os
from unittest.mock import patch

import pytest

from app.config import Settings


class TestSettingsDefaults:
    """Tests for Settings default values."""

    def test_pinecone_api_key_default_empty(self):
        """Test that Pinecone API key defaults to empty string."""
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert settings.pinecone_api_key == ""

    def test_ollama_base_url_default(self):
        """Test that Ollama base URL defaults to localhost."""
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert settings.ollama_base_url == "http://localhost:11434"

    def test_embedding_model_default(self):
        """Test that embedding model defaults to nomic-embed-text-v2-moe."""
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert settings.embedding_model == "nomic-embed-text-v2-moe:latest"

    def test_llm_model_default(self):
        """Test that LLM model defaults to llama3.2:1b."""
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert settings.llm_model == "llama3.2:1b"

    def test_pinecone_index_name_default(self):
        """Test that Pinecone index name defaults to rag-index."""
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert settings.pinecone_index_name == "rag-index"

    def test_retrieval_k_default(self):
        """Test that retrieval k defaults to 2."""
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert settings.retrieval_k == 2

    def test_chunk_size_default(self):
        """Test that chunk size defaults to 1000."""
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert settings.chunk_size == 1000

    def test_chunk_overlap_default(self):
        """Test that chunk overlap defaults to 200."""
        with patch.dict(os.environ, {}, clear=True):
            settings = Settings()
            assert settings.chunk_overlap == 200


class TestSettingsEnvOverrides:
    """Tests for Settings environment variable overrides."""

    def test_pinecone_api_key_override(self):
        """Test that Pinecone API key can be overridden via env var."""
        with patch.dict(os.environ, {"PINECONE_API_KEY": "test-key-123"}):
            settings = Settings()
            assert settings.pinecone_api_key == "test-key-123"

    def test_ollama_base_url_override(self):
        """Test that Ollama base URL can be overridden via env var."""
        with patch.dict(os.environ, {"OLLAMA_BASE_URL": "http://custom:11434"}):
            settings = Settings()
            assert settings.ollama_base_url == "http://custom:11434"

    def test_embedding_model_override(self):
        """Test that embedding model can be overridden via env var."""
        with patch.dict(os.environ, {"EMBEDDING_MODEL": "custom-embed:latest"}):
            settings = Settings()
            assert settings.embedding_model == "custom-embed:latest"

    def test_llm_model_override(self):
        """Test that LLM model can be overridden via env var."""
        with patch.dict(os.environ, {"LLM_MODEL": "mistral:7b"}):
            settings = Settings()
            assert settings.llm_model == "mistral:7b"

    def test_pinecone_index_name_override(self):
        """Test that Pinecone index name can be overridden via env var."""
        with patch.dict(os.environ, {"PINECONE_INDEX_NAME": "my-custom-index"}):
            settings = Settings()
            assert settings.pinecone_index_name == "my-custom-index"

    def test_retrieval_k_override(self):
        """Test that retrieval k can be overridden via env var."""
        with patch.dict(os.environ, {"RETRIEVAL_K": "5"}):
            settings = Settings()
            assert settings.retrieval_k == 5

    def test_chunk_size_override(self):
        """Test that chunk size can be overridden via env var."""
        with patch.dict(os.environ, {"CHUNK_SIZE": "2000"}):
            settings = Settings()
            assert settings.chunk_size == 2000

    def test_chunk_overlap_override(self):
        """Test that chunk overlap can be overridden via env var."""
        with patch.dict(os.environ, {"CHUNK_OVERLAP": "500"}):
            settings = Settings()
            assert settings.chunk_overlap == 500


class TestSettingsCaseInsensitive:
    """Tests for Settings case-insensitive environment variables."""

    def test_case_insensitive_env_vars(self):
        """Test that env vars are case insensitive."""
        with patch.dict(os.environ, {
            "pinecone_api_key": "lowercase-key",
            "OLLAMA_BASE_URL": "http://test:11434"
        }):
            settings = Settings()
            assert settings.pinecone_api_key == "lowercase-key"
            assert settings.ollama_base_url == "http://test:11434"