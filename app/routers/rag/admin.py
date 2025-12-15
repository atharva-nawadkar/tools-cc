# app/routers/rag/admin.py
import logging
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...schemas.rag import (
    ProjectConfigCreate,
    ProjectConfigUpdate,
    ProjectConfigResponse,
)
from ...services.rag import crud

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rag/admin", tags=["RAG Admin"])


@router.post("/projects", response_model=ProjectConfigResponse, status_code=201)
async def create_project_config(
    config: ProjectConfigCreate,
    db: Session = Depends(get_db),
):
    """
    Create project configuration.
    
    Maps a project_id to a Vertex AI Search data store.
    Required before ingesting documents for a project.
    """
    # Check if already exists
    existing = crud.get_project_config(db, config.project_id)
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Project '{config.project_id}' already configured"
        )
    
    project_config = crud.create_project_config(
        db,
        project_id=config.project_id,
        data_store_id=config.gcp_data_store_id
    )
    
    logger.info(f"Created project config: {config.project_id}")
    return project_config


@router.get("/projects/{project_id}", response_model=ProjectConfigResponse)
async def get_project_config(
    project_id: str,
    db: Session = Depends(get_db),
):
    """Get project configuration."""
    config = crud.get_project_config(db, project_id)
    if not config:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
    return config


@router.put("/projects/{project_id}", response_model=ProjectConfigResponse)
async def update_project_config(
    project_id: str,
    update: ProjectConfigUpdate,
    db: Session = Depends(get_db),
):
    """Update project configuration (data store ID)."""
    config = crud.update_project_config(db, project_id, update.gcp_data_store_id)
    if not config:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
    
    logger.info(f"Updated project config: {project_id}")
    return config


@router.delete("/projects/{project_id}")
async def delete_project_config(
    project_id: str,
    db: Session = Depends(get_db),
):
    """Delete project configuration."""
    deleted = crud.delete_project_config(db, project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"Project '{project_id}' not found")
    
    logger.info(f"Deleted project config: {project_id}")
    return {
        "status": "deleted",
        "project_id": project_id,
        "message": "Project configuration deleted"
    }



