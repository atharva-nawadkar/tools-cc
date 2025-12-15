# tests/routers/test_items.py
import pytest
from httpx import AsyncClient
from unittest.mock import MagicMock, patch

from app.main import app

pytestmark = pytest.mark.asyncio


async def test_create_item_endpoint_exists():
    """
    Test that the create item endpoint is accessible (may return 401 without auth).
    """
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.post("/api/items/", json={"name": "Test", "description": "Test item"})
    
    # Should return 401 (unauthorized) or other status, but not 404
    assert response.status_code != 404


async def test_list_items_endpoint_exists():
    """
    Test that the list items endpoint is accessible.
    """
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/api/items/")
    
    # Should return 401 (unauthorized) or other status, but not 404
    assert response.status_code != 404


async def test_get_item_endpoint_exists():
    """
    Test that the get item by ID endpoint is accessible.
    """
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/api/items/1")
    
    # Should return 401 (unauthorized) or other status, but not 404
    assert response.status_code != 404


async def test_update_item_endpoint_exists():
    """
    Test that the update item endpoint is accessible.
    """
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.put("/api/items/1")
    
    # Should return 401 (unauthorized) or other status, but not 404
    assert response.status_code != 404



