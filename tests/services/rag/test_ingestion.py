# tests/services/rag/test_ingestion.py
import pytest
from unittest.mock import patch
from io import BytesIO
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.core.database import Base
from tests.mocks.gcp_mocks import MockStorageClient, MockDocumentServiceClient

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


@patch('app.services.rag.ingestion.discoveryengine.DocumentServiceClient', MockDocumentServiceClient)
@patch('app.services.rag.storage.storage.Client', MockStorageClient)
@patch('app.services.rag.ingestion.get_rag_config')
@patch('app.services.rag.storage.get_rag_config')
def test_ingest_document(mock_storage_config, mock_ingestion_config, db):
    """Test complete ingestion pipeline."""
    # Configure mocks
    mock_storage_config.return_value.gcs_bucket_name = "test-bucket"
    mock_ingestion_config.return_value.gcs_bucket_name = "test-bucket"
    mock_ingestion_config.return_value.gcp_project_id = "test-project"
    mock_ingestion_config.return_value.gcp_location = "global"
    
    from app.services.rag.ingestion import IngestionService
    from app.services.rag import crud
    
    # Create project config
    crud.create_project_config(db, "test_project", "test_datastore")
    
    # Create mock file
    file = BytesIO(b"test file content")
    
    service = IngestionService()
    result = service.ingest_document(
        file=file,
        filename="test.pdf",
        project_id="test_project",
        agent_id="agent_001",
        data_store_id="test_datastore",
        db=db
    )
    
    assert "job_id" in result
    assert "doc_uuid" in result
    assert result["status"] == "processing"


@patch('app.services.rag.ingestion.discoveryengine.DocumentServiceClient', MockDocumentServiceClient)
@patch('app.services.rag.storage.storage.Client', MockStorageClient)
@patch('app.services.rag.ingestion.get_rag_config')
@patch('app.services.rag.storage.get_rag_config')
def test_ingest_document_creates_job(mock_storage_config, mock_ingestion_config, db):
    """Test that ingestion creates IngestJob record."""
    # Configure mocks
    mock_storage_config.return_value.gcs_bucket_name = "test-bucket"
    mock_ingestion_config.return_value.gcs_bucket_name = "test-bucket"
    mock_ingestion_config.return_value.gcp_project_id = "test-project"
    mock_ingestion_config.return_value.gcp_location = "global"
    
    from app.services.rag.ingestion import IngestionService
    from app.services.rag import crud
    
    # Create project config
    crud.create_project_config(db, "test_project", "test_datastore")
    
    # Create mock file
    file = BytesIO(b"test content")
    
    service = IngestionService()
    result = service.ingest_document(
        file=file,
        filename="test.pdf",
        project_id="test_project",
        agent_id="agent_001",
        data_store_id="test_datastore",
        db=db
    )
    
    # Verify job was created in database
    job = crud.get_ingest_job(db, result["job_id"])
    assert job is not None
    assert job.agent_id == "agent_001"
    assert job.status == "pending"


@patch('app.services.rag.ingestion.discoveryengine.DocumentServiceClient', MockDocumentServiceClient)
@patch('app.services.rag.storage.storage.Client', MockStorageClient)
@patch('app.services.rag.ingestion.get_rag_config')
@patch('app.services.rag.storage.get_rag_config')
def test_ingest_document_creates_metadata(mock_storage_config, mock_ingestion_config, db):
    """Test that ingestion creates DocumentMetadata record."""
    # Configure mocks
    mock_storage_config.return_value.gcs_bucket_name = "test-bucket"
    mock_ingestion_config.return_value.gcs_bucket_name = "test-bucket"
    mock_ingestion_config.return_value.gcp_project_id = "test-project"
    mock_ingestion_config.return_value.gcp_location = "global"
    
    from app.services.rag.ingestion import IngestionService
    from app.services.rag import crud
    
    # Create project config
    crud.create_project_config(db, "test_project", "test_datastore")
    
    # Create mock file
    file = BytesIO(b"test content")
    
    service = IngestionService()
    result = service.ingest_document(
        file=file,
        filename="report.pdf",
        project_id="test_project",
        agent_id="agent_001",
        data_store_id="test_datastore",
        db=db
    )
    
    # Verify document metadata was created
    doc = crud.get_document_by_uuid(db, result["doc_uuid"])
    assert doc is not None
    assert doc.original_filename == "report.pdf"
    assert doc.agent_id == "agent_001"
    assert doc.mime_type == "application/pdf"


def test_detect_mime_type():
    """Test MIME type detection from filename."""
    from app.services.rag.ingestion import IngestionService
    
    assert IngestionService._detect_mime_type("test.pdf") == "application/pdf"
    assert IngestionService._detect_mime_type("test.txt") == "text/plain"
    assert IngestionService._detect_mime_type("test.docx") == "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    assert IngestionService._detect_mime_type("test.xlsx") == "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    assert IngestionService._detect_mime_type("test.html") == "text/html"
    assert IngestionService._detect_mime_type("test.unknown") == "application/octet-stream"



