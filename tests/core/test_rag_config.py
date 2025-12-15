# tests/core/test_rag_config.py
import pytest
import os
from unittest.mock import patch, MagicMock


@patch("app.core.rag_config.config_loader")
def test_rag_config_loads_from_yaml(mock_loader):
    """Test RAG config loads successfully with YAML defaults."""
    mock_loader.get.side_effect = lambda key, default=None: {
        "rag.gcs_bucket_name": "test-bucket",
        "rag.gcp_project_id": "test-project",
        "rag.gcp_location": "global",
        "rag.gemini_location": "us-central1",
        "rag.gemini_model": "gemini-1.5-flash-001",
        "rag.default_data_store_id": None,
        "rag.max_file_size_mb": 10,
        "rag.allowed_file_types": ["pdf", "txt"],
    }.get(key, default)
    
    from app.core.rag_config import RAGConfig
    config = RAGConfig()
    
    assert config.gcs_bucket_name == "test-bucket"
    assert config.gcp_project_id == "test-project"
    assert config.gcp_location == "global"
    assert config.max_file_size_mb == 10


@patch("app.core.rag_config.config_loader")
def test_rag_config_env_override(mock_loader):
    """Test environment variables override YAML values."""
    # Simulate env var override behavior
    def mock_get(key, default=None):
        if key == "rag.max_file_size_mb":
            return 25  # Overridden by env var
        return {
            "rag.gcs_bucket_name": "test-bucket",
            "rag.gcp_project_id": "test-project",
            "rag.gcp_location": "global",
            "rag.gemini_location": "us-central1",
            "rag.gemini_model": "gemini-1.5-flash-001",
            "rag.default_data_store_id": None,
            "rag.allowed_file_types": ["pdf"],
        }.get(key, default)
    
    mock_loader.get.side_effect = mock_get
    
    from app.core.rag_config import RAGConfig
    config = RAGConfig()
    
    assert config.max_file_size_mb == 25  # Should be overridden


@patch("app.core.rag_config.config_loader")
def test_rag_config_fails_without_required(mock_loader):
    """Test raises error when required settings missing."""
    mock_loader.get.return_value = None
    
    from app.core.rag_config import RAGConfig
    
    with pytest.raises(ValueError) as exc_info:
        config = RAGConfig()
    
    assert "Required configuration" in str(exc_info.value)
    assert "rag.gcs_bucket_name" in str(exc_info.value)


@patch("app.core.rag_config.config_loader")
def test_rag_config_default_values(mock_loader):
    """Test optional configs use sensible defaults."""
    # Only provide required values
    def mock_get(key, default=None):
        if key == "rag.gcs_bucket_name":
            return "test-bucket"
        if key == "rag.gcp_project_id":
            return "test-project"
        # For all optional values, return the default
        return default
    
    mock_loader.get.side_effect = mock_get
    
    from app.core.rag_config import RAGConfig
    config = RAGConfig()
    
    # Should have defaults for optional configs
    assert config.gcp_location == "global"
    assert config.gemini_location == "us-central1"
    assert config.max_file_size_mb == 50


@patch("app.core.rag_config.config_loader")
def test_rag_config_file_types_list(mock_loader):
    """Test allowed_file_types is parsed as list."""
    mock_loader.get.side_effect = lambda key, default=None: {
        "rag.gcs_bucket_name": "test-bucket",
        "rag.gcp_project_id": "test-project",
        "rag.gcp_location": "global",
        "rag.gemini_location": "us-central1",
        "rag.gemini_model": "gemini-1.5-flash-001",
        "rag.default_data_store_id": None,
        "rag.max_file_size_mb": 10,
        "rag.allowed_file_types": ["pdf", "txt", "docx"],
    }.get(key, default)
    
    from app.core.rag_config import RAGConfig
    config = RAGConfig()
    
    assert isinstance(config.allowed_file_types, list)
    assert "pdf" in config.allowed_file_types
    assert "txt" in config.allowed_file_types
    assert len(config.allowed_file_types) == 3


@patch("app.core.rag_config.config_loader")
def test_get_rag_config_returns_instance(mock_loader):
    """Test get_rag_config function returns RAGConfig instance."""
    mock_loader.get.side_effect = lambda key, default=None: {
        "rag.gcs_bucket_name": "test-bucket",
        "rag.gcp_project_id": "test-project",
        "rag.gcp_location": "global",
        "rag.gemini_location": "us-central1",
        "rag.gemini_model": "gemini-1.5-flash-001",
        "rag.default_data_store_id": None,
        "rag.max_file_size_mb": 10,
        "rag.allowed_file_types": ["pdf"],
    }.get(key, default)
    
    from app.core.rag_config import get_rag_config, RAGConfig
    config = get_rag_config()
    
    assert isinstance(config, RAGConfig)



