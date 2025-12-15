# tests/routers/test_health.py
import pytest
from httpx import AsyncClient

from app.main import app

pytestmark = pytest.mark.asyncio


async def test_health_endpoint():
    """
    Test the health check endpoint returns correct status.
    """
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/api/health")
    
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


async def test_health_endpoint_structure():
    """
    Test the health check endpoint returns expected JSON structure.
    """
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/api/health")
    
    data = response.json()
    assert "status" in data
    assert isinstance(data["status"], str)



