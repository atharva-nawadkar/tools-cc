# app/services/rag/crud.py
from sqlalchemy.orm import Session
from typing import Optional
from datetime import datetime, timezone

from ...models.rag import ProjectConfig, IngestJob, DocumentMetadata


# ProjectConfig CRUD Operations

def get_project_config(db: Session, project_id: str) -> Optional[ProjectConfig]:
    """Get project configuration by project_id."""
    return db.query(ProjectConfig).filter(ProjectConfig.project_id == project_id).first()


def create_project_config(db: Session, project_id: str, data_store_id: str) -> ProjectConfig:
    """Create a new project configuration."""
    db_config = ProjectConfig(
        project_id=project_id,
        gcp_data_store_id=data_store_id
    )
    db.add(db_config)
    db.commit()
    db.refresh(db_config)
    return db_config


def update_project_config(db: Session, project_id: str, data_store_id: str) -> Optional[ProjectConfig]:
    """Update existing project configuration."""
    db_config = get_project_config(db, project_id)
    if db_config:
        db_config.gcp_data_store_id = data_store_id
        db.commit()
        db.refresh(db_config)
    return db_config


def delete_project_config(db: Session, project_id: str) -> bool:
    """Delete project configuration."""
    db_config = get_project_config(db, project_id)
    if db_config:
        db.delete(db_config)
        db.commit()
        return True
    return False


# IngestJob CRUD Operations

def create_ingest_job(
    db: Session, 
    job_id: str, 
    project_id: str, 
    agent_id: str
) -> IngestJob:
    """Create a new ingestion job record."""
    db_job = IngestJob(
        job_id=job_id,
        project_id=project_id,
        agent_id=agent_id,
        status="pending"
    )
    db.add(db_job)
    db.commit()
    db.refresh(db_job)
    return db_job


def update_ingest_job_status(
    db: Session,
    job_id: str,
    status: str,
    error_message: Optional[str] = None,
    document_count: Optional[int] = None
) -> Optional[IngestJob]:
    """Update ingestion job status."""
    db_job = db.query(IngestJob).filter(IngestJob.job_id == job_id).first()
    if db_job:
        db_job.status = status
        if error_message:
            db_job.error_message = error_message
        if document_count is not None:
            db_job.document_count = document_count
        if status in ["completed", "failed"]:
            db_job.completed_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(db_job)
    return db_job


def get_ingest_job(db: Session, job_id: str) -> Optional[IngestJob]:
    """Get ingestion job by ID."""
    return db.query(IngestJob).filter(IngestJob.job_id == job_id).first()


# DocumentMetadata CRUD Operations

def create_document_metadata(
    db: Session,
    doc_uuid: str,
    project_id: str,
    agent_id: str,
    original_filename: str,
    gcs_uri: str,
    mime_type: str,
    file_size_bytes: int,
    ingest_job_id: Optional[int] = None
) -> DocumentMetadata:
    """Create document metadata record."""
    db_doc = DocumentMetadata(
        doc_uuid=doc_uuid,
        project_id=project_id,
        agent_id=agent_id,
        original_filename=original_filename,
        gcs_uri=gcs_uri,
        mime_type=mime_type,
        file_size_bytes=file_size_bytes,
        ingest_job_id=ingest_job_id
    )
    db.add(db_doc)
    db.commit()
    db.refresh(db_doc)
    return db_doc


def get_documents_by_agent(
    db: Session, 
    project_id: str, 
    agent_id: str,
    include_deleted: bool = False
) -> list[DocumentMetadata]:
    """Get all documents for a specific agent."""
    query = db.query(DocumentMetadata).filter(
        DocumentMetadata.project_id == project_id,
        DocumentMetadata.agent_id == agent_id
    )
    if not include_deleted:
        query = query.filter(DocumentMetadata.deleted_at.is_(None))
    return query.all()


def soft_delete_document(db: Session, doc_uuid: str) -> Optional[DocumentMetadata]:
    """Soft delete a document (sets deleted_at timestamp)."""
    db_doc = db.query(DocumentMetadata).filter(
        DocumentMetadata.doc_uuid == doc_uuid
    ).first()
    if db_doc:
        db_doc.deleted_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(db_doc)
    return db_doc


def get_document_by_uuid(db: Session, doc_uuid: str) -> Optional[DocumentMetadata]:
    """Get document by UUID."""
    return db.query(DocumentMetadata).filter(
        DocumentMetadata.doc_uuid == doc_uuid
    ).first()



