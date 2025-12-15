# app/services/rag/ingestion.py
import json
import uuid
import logging
from typing import BinaryIO
from sqlalchemy.orm import Session

from google.cloud import discoveryengine_v1beta as discoveryengine

from ...core.rag_config import get_rag_config
from .storage import get_storage_service
from . import crud

logger = logging.getLogger(__name__)


class IngestionService:
    """Document ingestion pipeline for Vertex AI Search."""
    
    def __init__(self):
        config = get_rag_config()
        self.gcp_project_id = config.gcp_project_id
        self.gcp_location = config.gcp_location
        self.storage_service = get_storage_service()
        self.doc_client = discoveryengine.DocumentServiceClient()
    
    def ingest_document(
        self,
        file: BinaryIO,
        filename: str,
        project_id: str,
        agent_id: str,
        data_store_id: str,
        db: Session
    ) -> dict:
        """
        Complete ingestion pipeline:
        1. Generate UUID
        2. Upload file to GCS
        3. Create JSONL manifest with metadata
        4. Trigger Vertex AI import
        5. Record job in database
        
        Args:
            file: File object with .read() method
            filename: Original filename
            project_id: Tenant project ID
            agent_id: Agent identifier
            data_store_id: Vertex AI Search data store ID
            db: Database session
            
        Returns:
            Dict with job_id and doc_uuid
        """
        # 1. Generate UUID and read file
        doc_uuid = str(uuid.uuid4())
        file_content = file.read()
        file_size = len(file_content)
        
        # Detect MIME type from filename
        mime_type = self._detect_mime_type(filename)
        
        logger.info(f"Starting ingestion: {filename} ({file_size} bytes)")
        
        try:
            # 2. Upload document to GCS
            doc_path = f"raw/{project_id}/{agent_id}/{doc_uuid}"
            doc_gcs_uri = self.storage_service.upload_file(
                file_content, 
                doc_path, 
                mime_type
            )
            
            # 3. Create JSONL manifest with metadata
            manifest = {
                "id": doc_uuid,
                "structData": {
                    "agent_id": agent_id,
                    "project_id": project_id,
                    "original_filename": filename
                },
                "content": {
                    "mimeType": mime_type,
                    "uri": doc_gcs_uri
                }
            }
            
            # 4. Upload manifest to GCS
            manifest_path = f"manifests/{project_id}/{doc_uuid}.jsonl"
            manifest_gcs_uri = self.storage_service.upload_file(
                json.dumps(manifest).encode('utf-8'),
                manifest_path,
                "application/json"
            )
            
            # 5. Trigger Vertex AI import
            operation = self._trigger_vertex_import(
                data_store_id, 
                manifest_gcs_uri
            )
            
            job_id = operation.operation.name
            logger.info(f"Triggered Vertex import: {job_id}")
            
            # 6. Record job in database
            db_job = crud.create_ingest_job(
                db, 
                job_id=job_id,
                project_id=project_id,
                agent_id=agent_id
            )
            
            # 7. Record document metadata
            crud.create_document_metadata(
                db,
                doc_uuid=doc_uuid,
                project_id=project_id,
                agent_id=agent_id,
                original_filename=filename,
                gcs_uri=doc_gcs_uri,
                mime_type=mime_type,
                file_size_bytes=file_size,
                ingest_job_id=db_job.id
            )
            
            return {
                "job_id": job_id,
                "doc_uuid": doc_uuid,
                "status": "processing"
            }
            
        except Exception as e:
            logger.error(f"Ingestion failed: {str(e)}")
            # Rollback: delete uploaded files
            try:
                self.storage_service.delete_file(doc_gcs_uri)
            except:
                pass
            raise
    
    def _trigger_vertex_import(
        self, 
        data_store_id: str, 
        manifest_uri: str
    ):
        """Trigger Vertex AI Search document import."""
        parent = self.doc_client.branch_path(
            project=self.gcp_project_id,
            location=self.gcp_location,
            data_store=data_store_id,
            branch="default_branch"
        )
        
        request = discoveryengine.ImportDocumentsRequest(
            parent=parent,
            gcs_source=discoveryengine.GcsSource(
                input_uris=[manifest_uri]
            ),
            reconciliation_mode=discoveryengine.ImportDocumentsRequest.ReconciliationMode.INCREMENTAL
        )
        
        operation = self.doc_client.import_documents(request=request)
        return operation
    
    @staticmethod
    def _detect_mime_type(filename: str) -> str:
        """Detect MIME type from file extension."""
        ext = filename.lower().split('.')[-1]
        mime_types = {
            'pdf': 'application/pdf',
            'txt': 'text/plain',
            'docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            'xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            'pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            'html': 'text/html',
            'htm': 'text/html',
        }
        return mime_types.get(ext, 'application/octet-stream')


# Singleton
_ingestion_service = None


def get_ingestion_service() -> IngestionService:
    """Get or create ingestion service singleton."""
    global _ingestion_service
    if _ingestion_service is None:
        _ingestion_service = IngestionService()
    return _ingestion_service



