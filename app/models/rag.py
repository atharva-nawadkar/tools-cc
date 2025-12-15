# app/models/rag.py
from sqlalchemy import Column, Integer, String, DateTime, BigInteger, Text, ForeignKey
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship

from ..core.database import Base


class ProjectConfig(Base):
    """Maps a logical Project to a Vertex AI Data Store."""
    __tablename__ = "rag_project_configs"

    id = Column(Integer, primary_key=True, index=True)
    project_id = Column(String, unique=True, index=True, nullable=False)
    gcp_data_store_id = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    ingest_jobs = relationship("IngestJob", back_populates="project_config")
    documents = relationship("DocumentMetadata", back_populates="project_config")


class IngestJob(Base):
    """Tracks document ingestion operations."""
    __tablename__ = "rag_ingest_jobs"

    id = Column(Integer, primary_key=True, index=True)
    job_id = Column(String, unique=True, index=True, nullable=False)  # Vertex operation name
    project_id = Column(String, ForeignKey("rag_project_configs.project_id"), nullable=False)
    agent_id = Column(String, index=True, nullable=False)
    status = Column(String, nullable=False, default="pending")  # pending, processing, completed, failed
    document_count = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # User tracking
    created_by_user_id = Column(String, nullable=True, index=True)
    created_by_email = Column(String, nullable=True)
    
    # Relationships
    project_config = relationship("ProjectConfig", back_populates="ingest_jobs")
    documents = relationship("DocumentMetadata", back_populates="ingest_job")


class DocumentMetadata(Base):
    """Metadata for documents indexed in Vertex AI Search."""
    __tablename__ = "rag_documents"

    id = Column(Integer, primary_key=True, index=True)
    doc_uuid = Column(String, unique=True, index=True, nullable=False)
    project_id = Column(String, ForeignKey("rag_project_configs.project_id"), nullable=False)
    agent_id = Column(String, index=True, nullable=False)
    original_filename = Column(String, nullable=False)
    gcs_uri = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)
    file_size_bytes = Column(BigInteger, nullable=False)
    ingest_job_id = Column(Integer, ForeignKey("rag_ingest_jobs.id"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    deleted_at = Column(DateTime(timezone=True), nullable=True)  # Soft delete
    
    # User tracking
    uploaded_by_user_id = Column(String, nullable=True, index=True)
    uploaded_by_email = Column(String, nullable=True)
    
    # Relationships
    project_config = relationship("ProjectConfig", back_populates="documents")
    ingest_job = relationship("IngestJob", back_populates="documents")

