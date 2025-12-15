# app/services/rag/storage.py
from google.cloud import storage
from typing import Optional
import logging

from ...core.rag_config import get_rag_config

logger = logging.getLogger(__name__)


class GCSStorageService:
    """Google Cloud Storage operations for RAG documents."""
    
    def __init__(self):
        config = get_rag_config()
        self.bucket_name = config.gcs_bucket_name
        self.client = storage.Client()
        self.bucket = self.client.bucket(self.bucket_name)
    
    def upload_file(
        self, 
        file_content: bytes, 
        destination_path: str, 
        content_type: str
    ) -> str:
        """
        Upload file to GCS.
        
        Args:
            file_content: File bytes
            destination_path: Path in bucket (e.g., "raw/project/agent/uuid.pdf")
            content_type: MIME type
            
        Returns:
            GCS URI (gs://bucket/path)
        """
        blob = self.bucket.blob(destination_path)
        blob.upload_from_string(file_content, content_type=content_type)
        logger.info(f"Uploaded file to {destination_path}")
        return f"gs://{self.bucket_name}/{destination_path}"
    
    def delete_file(self, gcs_uri: str) -> bool:
        """
        Delete file from GCS.
        
        Args:
            gcs_uri: Full GCS URI (gs://bucket/path)
            
        Returns:
            True if deleted, False if not found
        """
        # Extract path from gs://bucket/path
        path = gcs_uri.replace(f"gs://{self.bucket_name}/", "")
        blob = self.bucket.blob(path)
        
        if blob.exists():
            blob.delete()
            logger.info(f"Deleted file {gcs_uri}")
            return True
        return False
    
    def get_signed_url(self, gcs_uri: str, expiration_minutes: int = 60) -> str:
        """
        Generate temporary signed URL for file access.
        
        Args:
            gcs_uri: Full GCS URI
            expiration_minutes: URL validity in minutes
            
        Returns:
            Signed URL
        """
        from datetime import timedelta
        
        path = gcs_uri.replace(f"gs://{self.bucket_name}/", "")
        blob = self.bucket.blob(path)
        
        url = blob.generate_signed_url(
            version="v4",
            expiration=timedelta(minutes=expiration_minutes),
            method="GET"
        )
        return url
    
    def build_gcs_uri(self, path: str) -> str:
        """Build full GCS URI from path."""
        return f"gs://{self.bucket_name}/{path}"


# Singleton instance
_storage_service = None


def get_storage_service() -> GCSStorageService:
    """Get or create GCS storage service singleton."""
    global _storage_service
    if _storage_service is None:
        _storage_service = GCSStorageService()
    return _storage_service



