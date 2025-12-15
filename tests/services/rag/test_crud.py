# tests/services/rag/test_crud.py
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from app.models.rag import ProjectConfig, IngestJob, DocumentMetadata
from app.services.rag import crud

# Create in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture
def db():
    """Create test database."""
    Base.metadata.create_all(bind=engine)
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)


# ProjectConfig Tests
def test_create_project_config(db):
    """Test creating a project configuration."""
    config = crud.create_project_config(db, "test_project", "test_datastore")
    assert config.project_id == "test_project"
    assert config.gcp_data_store_id == "test_datastore"
    assert config.id is not None


def test_get_project_config(db):
    """Test retrieving a project configuration."""
    crud.create_project_config(db, "test_project", "test_datastore")
    config = crud.get_project_config(db, "test_project")
    assert config is not None
    assert config.project_id == "test_project"


def test_get_project_config_not_found(db):
    """Test retrieving a non-existent project configuration."""
    config = crud.get_project_config(db, "nonexistent")
    assert config is None


def test_update_project_config(db):
    """Test updating a project configuration."""
    crud.create_project_config(db, "test_project", "old_datastore")
    updated = crud.update_project_config(db, "test_project", "new_datastore")
    assert updated.gcp_data_store_id == "new_datastore"


def test_delete_project_config(db):
    """Test deleting a project configuration."""
    crud.create_project_config(db, "test_project", "test_datastore")
    result = crud.delete_project_config(db, "test_project")
    assert result is True
    config = crud.get_project_config(db, "test_project")
    assert config is None


def test_delete_nonexistent_project_config(db):
    """Test deleting a non-existent project configuration."""
    result = crud.delete_project_config(db, "nonexistent")
    assert result is False


# IngestJob Tests
def test_create_ingest_job(db):
    """Test creating an ingestion job."""
    crud.create_project_config(db, "test_project", "test_datastore")
    job = crud.create_ingest_job(db, "job_123", "test_project", "agent_001")
    assert job.job_id == "job_123"
    assert job.project_id == "test_project"
    assert job.agent_id == "agent_001"
    assert job.status == "pending"
    assert job.document_count == 0


def test_get_ingest_job(db):
    """Test retrieving an ingestion job."""
    crud.create_project_config(db, "test_project", "test_datastore")
    crud.create_ingest_job(db, "job_123", "test_project", "agent_001")
    job = crud.get_ingest_job(db, "job_123")
    assert job is not None
    assert job.job_id == "job_123"


def test_update_ingest_job_status(db):
    """Test updating ingestion job status."""
    crud.create_project_config(db, "test_project", "test_datastore")
    job = crud.create_ingest_job(db, "job_123", "test_project", "agent_001")
    updated = crud.update_ingest_job_status(db, "job_123", "completed", document_count=5)
    assert updated.status == "completed"
    assert updated.document_count == 5
    assert updated.completed_at is not None


def test_update_ingest_job_with_error(db):
    """Test updating ingestion job with error."""
    crud.create_project_config(db, "test_project", "test_datastore")
    crud.create_ingest_job(db, "job_123", "test_project", "agent_001")
    updated = crud.update_ingest_job_status(db, "job_123", "failed", error_message="Upload failed")
    assert updated.status == "failed"
    assert updated.error_message == "Upload failed"
    assert updated.completed_at is not None


# DocumentMetadata Tests
def test_create_document_metadata(db):
    """Test creating document metadata."""
    crud.create_project_config(db, "test_project", "test_datastore")
    doc = crud.create_document_metadata(
        db,
        doc_uuid="doc_123",
        project_id="test_project",
        agent_id="agent_001",
        original_filename="test.pdf",
        gcs_uri="gs://bucket/test.pdf",
        mime_type="application/pdf",
        file_size_bytes=1024
    )
    assert doc.doc_uuid == "doc_123"
    assert doc.project_id == "test_project"
    assert doc.agent_id == "agent_001"
    assert doc.original_filename == "test.pdf"
    assert doc.file_size_bytes == 1024


def test_get_document_by_uuid(db):
    """Test retrieving a document by UUID."""
    crud.create_project_config(db, "test_project", "test_datastore")
    crud.create_document_metadata(
        db, "doc_123", "test_project", "agent_001", "test.pdf",
        "gs://bucket/test.pdf", "application/pdf", 1024
    )
    doc = crud.get_document_by_uuid(db, "doc_123")
    assert doc is not None
    assert doc.doc_uuid == "doc_123"


def test_get_documents_by_agent(db):
    """Test retrieving documents by agent."""
    crud.create_project_config(db, "test_project", "test_datastore")
    crud.create_document_metadata(
        db, "doc_1", "test_project", "agent_001", "file1.pdf",
        "gs://bucket/file1.pdf", "application/pdf", 1024
    )
    crud.create_document_metadata(
        db, "doc_2", "test_project", "agent_001", "file2.pdf",
        "gs://bucket/file2.pdf", "application/pdf", 2048
    )
    crud.create_document_metadata(
        db, "doc_3", "test_project", "agent_002", "file3.pdf",
        "gs://bucket/file3.pdf", "application/pdf", 3072
    )
    
    docs = crud.get_documents_by_agent(db, "test_project", "agent_001")
    assert len(docs) == 2
    
    docs = crud.get_documents_by_agent(db, "test_project", "agent_002")
    assert len(docs) == 1


def test_soft_delete_document(db):
    """Test soft deleting a document."""
    crud.create_project_config(db, "test_project", "test_datastore")
    doc = crud.create_document_metadata(
        db, "doc_123", "test_project", "agent_001", "test.pdf",
        "gs://bucket/test.pdf", "application/pdf", 1024
    )
    
    # Verify document exists
    docs = crud.get_documents_by_agent(db, "test_project", "agent_001")
    assert len(docs) == 1
    
    # Soft delete
    deleted = crud.soft_delete_document(db, "doc_123")
    assert deleted is not None
    assert deleted.deleted_at is not None
    
    # Should not appear in default query
    docs = crud.get_documents_by_agent(db, "test_project", "agent_001")
    assert len(docs) == 0
    
    # Should appear when including deleted
    docs = crud.get_documents_by_agent(db, "test_project", "agent_001", include_deleted=True)
    assert len(docs) == 1


def test_document_with_ingest_job(db):
    """Test creating document with associated ingest job."""
    crud.create_project_config(db, "test_project", "test_datastore")
    job = crud.create_ingest_job(db, "job_123", "test_project", "agent_001")
    
    doc = crud.create_document_metadata(
        db, "doc_123", "test_project", "agent_001", "test.pdf",
        "gs://bucket/test.pdf", "application/pdf", 1024,
        ingest_job_id=job.id
    )
    
    assert doc.ingest_job_id == job.id



