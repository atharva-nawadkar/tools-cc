# tests/services/rag/test_storage.py
import pytest
from unittest.mock import patch

from tests.mocks.gcp_mocks import MockStorageClient


@patch('app.services.rag.storage.storage.Client', MockStorageClient)
@patch('app.services.rag.storage.get_rag_config')
def test_upload_file(mock_config):
    """Test file upload to GCS."""
    mock_config.return_value.gcs_bucket_name = "test-bucket"
    
    from app.services.rag.storage import GCSStorageService
    service = GCSStorageService()
    
    uri = service.upload_file(
        b"test content",
        "test/path.txt",
        "text/plain"
    )
    
    assert uri == "gs://test-bucket/test/path.txt"


@patch('app.services.rag.storage.storage.Client', MockStorageClient)
@patch('app.services.rag.storage.get_rag_config')
def test_delete_file(mock_config):
    """Test file deletion from GCS."""
    mock_config.return_value.gcs_bucket_name = "test-bucket"
    
    from app.services.rag.storage import GCSStorageService
    service = GCSStorageService()
    
    # Upload then delete
    service.upload_file(b"test", "test/file.txt", "text/plain")
    result = service.delete_file("gs://test-bucket/test/file.txt")
    
    assert result is True


@patch('app.services.rag.storage.storage.Client', MockStorageClient)
@patch('app.services.rag.storage.get_rag_config')
def test_delete_nonexistent_file(mock_config):
    """Test deleting a file that doesn't exist."""
    mock_config.return_value.gcs_bucket_name = "test-bucket"
    
    from app.services.rag.storage import GCSStorageService
    service = GCSStorageService()
    
    result = service.delete_file("gs://test-bucket/nonexistent.txt")
    
    assert result is False


@patch('app.services.rag.storage.storage.Client', MockStorageClient)
@patch('app.services.rag.storage.get_rag_config')
def test_build_gcs_uri(mock_config):
    """Test building GCS URI from path."""
    mock_config.return_value.gcs_bucket_name = "test-bucket"
    
    from app.services.rag.storage import GCSStorageService
    service = GCSStorageService()
    
    uri = service.build_gcs_uri("test/path.txt")
    
    assert uri == "gs://test-bucket/test/path.txt"


@patch('app.services.rag.storage.storage.Client', MockStorageClient)
@patch('app.services.rag.storage.get_rag_config')
def test_get_signed_url(mock_config):
    """Test generating signed URL."""
    mock_config.return_value.gcs_bucket_name = "test-bucket"
    
    from app.services.rag.storage import GCSStorageService
    service = GCSStorageService()
    
    # Upload file first
    service.upload_file(b"test", "test/file.txt", "text/plain")
    
    # Get signed URL
    url = service.get_signed_url("gs://test-bucket/test/file.txt")
    
    assert "storage.googleapis.com" in url
    assert "signature=mock" in url


@patch('app.services.rag.storage.storage.Client', MockStorageClient)
@patch('app.services.rag.storage.get_rag_config')
def test_get_storage_service_singleton(mock_config):
    """Test storage service singleton pattern."""
    mock_config.return_value.gcs_bucket_name = "test-bucket"
    
    from app.services.rag.storage import get_storage_service
    
    service1 = get_storage_service()
    service2 = get_storage_service()
    
    # Should return same instance
    assert service1 is service2



