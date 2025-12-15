# tests/routers/rag/test_rag_router.py
import pytest
from httpx import AsyncClient
from unittest.mock import patch
from io import BytesIO
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import Base
from app.services.rag import crud
from tests.mocks.gcp_mocks import MockStorageClient, MockDocumentServiceClient, MockSearchServiceClient, MockGenerativeModel

# Create in-memory SQLite for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

pytestmark = pytest.mark.asyncio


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


@pytest.fixture
def setup_project(db):
    """Create project config for testing."""
    crud.create_project_config(db, "test_project", "test_datastore")
    yield
    # Cleanup handled by db fixture


@patch('app.services.rag.ingestion.discoveryengine.DocumentServiceClient', MockDocumentServiceClient)
@patch('app.services.rag.storage.storage.Client', MockStorageClient)
@patch('app.services.rag.ingestion.get_rag_config')
@patch('app.services.rag.storage.get_rag_config')
async def test_ingest_document_endpoint(mock_storage_config, mock_ingestion_config, db, setup_project):
    """Test document ingestion endpoint."""
    mock_storage_config.return_value.gcs_bucket_name = "test-bucket"
    mock_ingestion_config.return_value.gcs_bucket_name = "test-bucket"
    mock_ingestion_config.return_value.gcp_project_id = "test-project"
    mock_ingestion_config.return_value.gcp_location = "global"
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        # Create multipart form data
        files = {"file": ("test.pdf", BytesIO(b"test content"), "application/pdf")}
        data = {
            "project_id": "test_project",
            "agent_id": "agent_001"
        }
        
        response = await ac.post("/api/rag/ingest", files=files, data=data)
    
    assert response.status_code == 200
    result = response.json()
    assert "job_id" in result
    assert "doc_uuid" in result
    assert result["status"] == "processing"


async def test_ingest_without_project_config(db):
    """Test ingestion fails without project config."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        files = {"file": ("test.pdf", BytesIO(b"test"), "application/pdf")}
        data = {
            "project_id": "nonexistent_project",
            "agent_id": "agent_001"
        }
        
        response = await ac.post("/api/rag/ingest", files=files, data=data)
    
    assert response.status_code == 404
    assert "not configured" in response.json()["detail"]


@patch('app.services.rag.retrieval.discoveryengine.SearchServiceClient', MockSearchServiceClient)
@patch('app.services.rag.retrieval.GenerativeModel', MockGenerativeModel)
@patch('app.services.rag.retrieval.get_rag_config')
@patch('app.services.rag.retrieval.vertexai.init')
async def test_query_endpoint(mock_vertex_init, mock_config, db, setup_project):
    """Test RAG query endpoint."""
    mock_config.return_value.gcp_project_id = "test-project"
    mock_config.return_value.gcp_location = "global"
    mock_config.return_value.gemini_location = "us-central1"
    mock_config.return_value.gemini_model = "gemini-1.5-flash"
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        payload = {
            "query": "What is the revenue?",
            "agent_id": "agent_001",
            "project_id": "test_project",
            "temperature": 0.2,
            "max_results": 5
        }
        
        response = await ac.post("/api/rag/query", json=payload)
    
    assert response.status_code == 200
    result = response.json()
    assert "answer" in result
    assert "citations" in result
    assert result["agent_id"] == "agent_001"


async def test_get_job_status(db, setup_project):
    """Test job status endpoint."""
    # Create a job
    job = crud.create_ingest_job(db, "job_123", "test_project", "agent_001")
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get(f"/api/rag/jobs/{job.job_id}")
    
    assert response.status_code == 200
    result = response.json()
    assert result["job_id"] == "job_123"
    assert result["status"] == "pending"


async def test_list_documents(db, setup_project):
    """Test document listing endpoint."""
    # Create some documents
    crud.create_document_metadata(
        db, "doc1", "test_project", "agent_001", "file1.pdf",
        "gs://bucket/file1.pdf", "application/pdf", 1024
    )
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        payload = {
            "project_id": "test_project",
            "agent_id": "agent_001",
            "include_deleted": False
        }
        response = await ac.post("/api/rag/documents/list", json=payload)
    
    assert response.status_code == 200
    result = response.json()
    assert result["total_count"] == 1
    assert len(result["documents"]) == 1


async def test_delete_document(db, setup_project):
    """Test document deletion endpoint."""
    doc = crud.create_document_metadata(
        db, "doc_to_delete", "test_project", "agent_001", "file.pdf",
        "gs://bucket/file.pdf", "application/pdf", 1024
    )
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.delete(f"/api/rag/documents/{doc.doc_uuid}")
    
    assert response.status_code == 200
    assert response.json()["status"] == "deleted"



