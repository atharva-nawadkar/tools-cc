# app/schemas/rag.py
from pydantic import BaseModel
from datetime import datetime
from typing import Optional


# ProjectConfig Schemas
class ProjectConfigBase(BaseModel):
    project_id: str
    gcp_data_store_id: str


class ProjectConfigCreate(ProjectConfigBase):
    pass


class ProjectConfigUpdate(BaseModel):
    gcp_data_store_id: str


class ProjectConfigResponse(ProjectConfigBase):
    id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# IngestJob Schemas
class IngestJobResponse(BaseModel):
    id: int
    job_id: str
    project_id: str
    agent_id: str
    status: str
    document_count: int
    error_message: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# DocumentMetadata Schemas
class DocumentMetadataResponse(BaseModel):
    id: int
    doc_uuid: str
    project_id: str
    agent_id: str
    original_filename: str
    gcs_uri: str
    mime_type: str
    file_size_bytes: int
    created_at: datetime
    deleted_at: Optional[datetime]
    
    class Config:
        from_attributes = True



