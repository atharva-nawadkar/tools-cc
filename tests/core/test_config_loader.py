# tests/core/test_config_loader.py
import pytest
import os
from unittest.mock import patch, mock_open, MagicMock
from pathlib import Path


def test_config_loader_parses_yaml():
    """Test config loader successfully parses YAML file."""
    yaml_content = """
default_environment: development
environments:
  development:
    rag:
      gcs_bucket_name: test-bucket
      gcp_project_id: test-project
"""
    with patch("builtins.open", mock_open(read_data=yaml_content)):
        with patch("pathlib.Path.exists", return_value=True):
            from app.core.config_loader import ConfigLoader
            loader = ConfigLoader("config.yaml")
            
            assert loader.config_data is not None
            assert "environments" in loader.config_data
            assert loader.environment == "development"


def test_config_loader_gets_nested_value():
    """Test getting nested configuration values."""
    yaml_content = """
default_environment: development
environments:
  development:
    rag:
      gcs_bucket_name: test-bucket
      max_file_size_mb: 10
"""
    with patch("builtins.open", mock_open(read_data=yaml_content)):
        with patch("pathlib.Path.exists", return_value=True):
            from app.core.config_loader import ConfigLoader
            loader = ConfigLoader("config.yaml")
            
            assert loader.get("rag.gcs_bucket_name") == "test-bucket"
            assert loader.get("rag.max_file_size_mb") == 10


@patch.dict(os.environ, {"RAG_MAX_FILE_SIZE_MB": "25"})
def test_env_var_overrides_yaml():
    """Test environment variables take precedence over YAML."""
    yaml_content = """
default_environment: development
environments:
  development:
    rag:
      max_file_size_mb: 10
"""
    with patch("builtins.open", mock_open(read_data=yaml_content)):
        with patch("pathlib.Path.exists", return_value=True):
            from app.core.config_loader import ConfigLoader
            loader = ConfigLoader("config.yaml")
            
            # Env var should override YAML value
            assert loader.get("rag.max_file_size_mb") == 25


def test_config_loader_handles_missing_key():
    """Test returns default when key not found."""
    yaml_content = """
default_environment: development
environments:
  development:
    rag:
      gcs_bucket_name: test-bucket
"""
    with patch("builtins.open", mock_open(read_data=yaml_content)):
        with patch("pathlib.Path.exists", return_value=True):
            from app.core.config_loader import ConfigLoader
            loader = ConfigLoader("config.yaml")
            
            assert loader.get("rag.nonexistent_key", "default_value") == "default_value"


def test_config_loader_parses_env_types():
    """Test environment variables are parsed to correct types."""
    from app.core.config_loader import ConfigLoader
    
    # Test boolean
    assert ConfigLoader._parse_env_value("true") is True
    assert ConfigLoader._parse_env_value("false") is False
    assert ConfigLoader._parse_env_value("yes") is True
    assert ConfigLoader._parse_env_value("no") is False
    
    # Test integer
    assert ConfigLoader._parse_env_value("42") == 42
    
    # Test float
    assert ConfigLoader._parse_env_value("3.14") == 3.14
    
    # Test string
    assert ConfigLoader._parse_env_value("hello") == "hello"
    
    # Test null
    assert ConfigLoader._parse_env_value("null") is None
    assert ConfigLoader._parse_env_value("none") is None



