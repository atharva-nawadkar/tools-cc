# app/schemas/rag_api.py
from pydantic import BaseModel, Field
from typing import Optional, List


# Ingestion Schemas
class IngestRequest(BaseModel):
    """Request for document ingestion (used with multipart/form-data)."""
    project_id: str = Field(..., description="Tenant project ID")
    agent_id: str = Field(..., description="Agent identifier for filtering")
    
    class Config:
        json_schema_extra = {
            "example": {
                "project_id": "supervity_corp",
                "agent_id": "agent_sales_bot"
            }
        }


class IngestResponse(BaseModel):
    """Response after document ingestion."""
    job_id: str
    doc_uuid: str
    status: str
    message: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "job_id": "projects/.../operations/123",
                "doc_uuid": "abc-123-def",
                "status": "processing",
                "message": "Document uploaded and import triggered"
            }
        }


# Query Schemas
class QueryRequest(BaseModel):
    """Request for RAG query."""
    query: str = Field(..., min_length=1, description="User question")
    agent_id: str = Field(..., description="Agent ID to query against")
    project_id: str = Field(..., description="Project ID for data store lookup")
    temperature: Optional[float] = Field(0.2, ge=0.0, le=1.0, description="Generation temperature")
    max_results: Optional[int] = Field(5, ge=1, le=20, description="Max search results")
    
    class Config:
        json_schema_extra = {
            "example": {
                "query": "What is the Q3 revenue?",
                "agent_id": "agent_sales_bot",
                "project_id": "supervity_corp",
                "temperature": 0.2,
                "max_results": 5
            }
        }


class Citation(BaseModel):
    """Citation from search results."""
    source_number: int
    filename: str
    snippet: str


class QueryResponse(BaseModel):
    """Response for RAG query."""
    answer: str
    citations: List[Citation]
    context_used: str
    agent_id: str
    
    class Config:
        json_schema_extra = {
            "example": {
                "answer": "The Q3 revenue was $1.2M...",
                "citations": [
                    {
                        "source_number": 1,
                        "filename": "Q3_report.pdf",
                        "snippet": "Total revenue for Q3..."
                    }
                ],
                "context_used": "[Source 1]: Total revenue...",
                "agent_id": "agent_sales_bot"
            }
        }


# Job Status Schemas
class JobStatusResponse(BaseModel):
    """Response for job status check."""
    job_id: str
    status: str
    document_count: int
    error_message: Optional[str]
    created_at: str
    completed_at: Optional[str]


# Document List Schemas
class DocumentListRequest(BaseModel):
    """Request to list documents for an agent."""
    project_id: str
    agent_id: str
    include_deleted: Optional[bool] = False


class DocumentItem(BaseModel):
    """Individual document in list."""
    doc_uuid: str
    original_filename: str
    file_size_bytes: int
    mime_type: str
    created_at: str
    deleted_at: Optional[str]


class DocumentListResponse(BaseModel):
    """Response with list of documents."""
    project_id: str
    agent_id: str
    documents: List[DocumentItem]
    total_count: int



