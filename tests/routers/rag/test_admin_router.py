# tests/routers/rag/test_admin_router.py
import pytest
from httpx import AsyncClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.main import app
from app.core.database import Base
from app.services.rag import crud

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


async def test_create_project_config(db):
    """Test creating project configuration."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        payload = {
            "project_id": "new_project",
            "gcp_data_store_id": "new_datastore"
        }
        response = await ac.post("/api/rag/admin/projects", json=payload)
    
    assert response.status_code == 201
    result = response.json()
    assert result["project_id"] == "new_project"
    assert result["gcp_data_store_id"] == "new_datastore"


async def test_create_duplicate_project(db):
    """Test creating duplicate project fails."""
    crud.create_project_config(db, "existing_project", "datastore")
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        payload = {
            "project_id": "existing_project",
            "gcp_data_store_id": "datastore"
        }
        response = await ac.post("/api/rag/admin/projects", json=payload)
    
    assert response.status_code == 409


async def test_get_project_config(db):
    """Test getting project configuration."""
    crud.create_project_config(db, "test_project", "test_datastore")
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/api/rag/admin/projects/test_project")
    
    assert response.status_code == 200
    result = response.json()
    assert result["project_id"] == "test_project"


async def test_update_project_config(db):
    """Test updating project configuration."""
    crud.create_project_config(db, "test_project", "old_datastore")
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        payload = {"gcp_data_store_id": "new_datastore"}
        response = await ac.put("/api/rag/admin/projects/test_project", json=payload)
    
    assert response.status_code == 200
    result = response.json()
    assert result["gcp_data_store_id"] == "new_datastore"


async def test_delete_project_config(db):
    """Test deleting project configuration."""
    crud.create_project_config(db, "test_project", "test_datastore")
    
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.delete("/api/rag/admin/projects/test_project")
    
    assert response.status_code == 200
    assert response.json()["status"] == "deleted"


async def test_get_nonexistent_project(db):
    """Test getting non-existent project returns 404."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/api/rag/admin/projects/nonexistent")
    
    assert response.status_code == 404


async def test_update_nonexistent_project(db):
    """Test updating non-existent project returns 404."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        payload = {"gcp_data_store_id": "new_datastore"}
        response = await ac.put("/api/rag/admin/projects/nonexistent", json=payload)
    
    assert response.status_code == 404


async def test_delete_nonexistent_project(db):
    """Test deleting non-existent project returns 404."""
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.delete("/api/rag/admin/projects/nonexistent")
    
    assert response.status_code == 404



