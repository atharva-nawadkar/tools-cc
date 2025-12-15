# app/routers/rag/router.py
import logging
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...schemas.rag_api import (
    IngestResponse,
    QueryRequest,
    QueryResponse,
    JobStatusResponse,
    DocumentListRequest,
    DocumentListResponse,
    DocumentItem,
)
from ...services.rag import (
    get_ingestion_service,
    get_retrieval_service,
    crud,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/rag", tags=["RAG"])


@router.post("/ingest", response_model=IngestResponse)
async def ingest_document(
    file: UploadFile = File(..., description="Document file to ingest"),
    project_id: str = Form(..., description="Tenant project ID"),
    agent_id: str = Form(..., description="Agent identifier"),
    db: Session = Depends(get_db),
):
    """
    Ingest a document into the RAG system.
    
    Steps:
    1. Validate file type and size
    2. Get project configuration (data store ID)
    3. Upload to GCS and trigger Vertex AI import
    4. Record job and metadata in database
    
    Returns job_id for status tracking.
    """
    logger.info(f"Ingestion request: {file.filename} for agent {agent_id}")
    
    # Validate file
    if not file.filename:
        raise HTTPException(status_code=400, detail="No file provided")
    
    # Get project config to get data_store_id
    project_config = crud.get_project_config(db, project_id)
    if not project_config:
        raise HTTPException(
            status_code=404,
            detail=f"Project '{project_id}' not configured. Please create project config first."
        )
    
    try:
        # Call ingestion service
        ingestion_service = get_ingestion_service()
        result = ingestion_service.ingest_document(
            file=file.file,
            filename=file.filename,
            project_id=project_id,
            agent_id=agent_id,
            data_store_id=project_config.gcp_data_store_id,
            db=db
        )
        
        return IngestResponse(
            job_id=result["job_id"],
            doc_uuid=result["doc_uuid"],
            status=result["status"],
            message=f"Document '{file.filename}' uploaded successfully. Import in progress."
        )
    
    except Exception as e:
        logger.error(f"Ingestion failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Ingestion failed: {str(e)}")


@router.post("/query", response_model=QueryResponse)
async def query_rag(
    request: QueryRequest,
    db: Session = Depends(get_db),
):
    """
    Query the RAG system with a question.
    
    Steps:
    1. Get project config (data store ID)
    2. Search Vertex AI with agent_id filter
    3. Generate answer with Gemini
    
    Returns answer with citations.
    """
    logger.info(f"Query: '{request.query}' for agent {request.agent_id}")
    
    # Get project config
    project_config = crud.get_project_config(db, request.project_id)
    if not project_config:
        raise HTTPException(
            status_code=404,
            detail=f"Project '{request.project_id}' not configured."
        )
    
    try:
        # Call retrieval service
        retrieval_service = get_retrieval_service()
        result = retrieval_service.search_and_generate(
            query=request.query,
            agent_id=request.agent_id,
            data_store_id=project_config.gcp_data_store_id,
            temperature=request.temperature,
            max_results=request.max_results
        )
        
        return QueryResponse(
            answer=result["answer"],
            citations=result["citations"],
            context_used=result["context_used"],
            agent_id=request.agent_id
        )
    
    except Exception as e:
        logger.error(f"Query failed: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Query failed: {str(e)}")


@router.get("/jobs/{job_id}", response_model=JobStatusResponse)
async def get_job_status(
    job_id: str,
    db: Session = Depends(get_db),
):
    """
    Get status of an ingestion job.
    
    Returns job status, document count, and any errors.
    """
    job = crud.get_ingest_job(db, job_id)
    if not job:
        raise HTTPException(status_code=404, detail=f"Job '{job_id}' not found")
    
    return JobStatusResponse(
        job_id=job.job_id,
        status=job.status,
        document_count=job.document_count,
        error_message=job.error_message,
        created_at=job.created_at.isoformat(),
        completed_at=job.completed_at.isoformat() if job.completed_at else None
    )


@router.post("/documents/list", response_model=DocumentListResponse)
async def list_documents(
    request: DocumentListRequest,
    db: Session = Depends(get_db),
):
    """
    List all documents for a specific agent.
    
    Optionally include soft-deleted documents.
    """
    documents = crud.get_documents_by_agent(
        db,
        project_id=request.project_id,
        agent_id=request.agent_id,
        include_deleted=request.include_deleted
    )
    
    doc_items = [
        DocumentItem(
            doc_uuid=doc.doc_uuid,
            original_filename=doc.original_filename,
            file_size_bytes=doc.file_size_bytes,
            mime_type=doc.mime_type,
            created_at=doc.created_at.isoformat(),
            deleted_at=doc.deleted_at.isoformat() if doc.deleted_at else None
        )
        for doc in documents
    ]
    
    return DocumentListResponse(
        project_id=request.project_id,
        agent_id=request.agent_id,
        documents=doc_items,
        total_count=len(doc_items)
    )


@router.delete("/documents/{doc_uuid}")
async def delete_document(
    doc_uuid: str,
    db: Session = Depends(get_db),
):
    """
    Soft delete a document.
    
    Sets deleted_at timestamp. Document remains in database for audit.
    """
    doc = crud.soft_delete_document(db, doc_uuid)
    if not doc:
        raise HTTPException(status_code=404, detail=f"Document '{doc_uuid}' not found")
    
    return {
        "status": "deleted",
        "doc_uuid": doc_uuid,
        "message": "Document soft-deleted successfully"
    }



