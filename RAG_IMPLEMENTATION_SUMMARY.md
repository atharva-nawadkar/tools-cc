# RAG Microservice Backend - Implementation Summary

> **Generated:** December 15, 2025  
> **Status:** Implementation Complete (Pending Git Commit)

---

## Overview

A complete **RAG (Retrieval-Augmented Generation) microservice** was implemented for the Supervity Template platform. The implementation integrates with Google Cloud Platform services including **Vertex AI Search**, **Google Cloud Storage (GCS)**, and **Gemini** for AI-powered document retrieval and answer generation.

### Key Design Decisions

1. **Simplified Pipeline**: No file normalization - Vertex AI Search handles document parsing natively (PDF, DOCX, XLSX, etc.)
2. **Multi-Tenant Isolation**: Documents are filtered by `agent_id` metadata during search to ensure data isolation
3. **Modular Router Architecture**: RAG endpoints are organized in separate routers for maintainability
4. **YAML-Based Configuration**: Centralized config with environment variable overrides

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    RAG Microservice                          │
├─────────────────────────────────────────────────────────────┤
│                                                              │
│  ┌─────────────┐    ┌─────────────┐    ┌────────────────┐   │
│  │   Ingest    │    │    Query    │    │     Admin      │   │
│  │   Router    │    │   Router    │    │    Router      │   │
│  └──────┬──────┘    └──────┬──────┘    └───────┬────────┘   │
│         │                  │                   │             │
│         ▼                  ▼                   ▼             │
│  ┌─────────────────────────────────────────────────────────┐ │
│  │                    Service Layer                         │ │
│  │  ┌─────────┐  ┌──────────┐  ┌───────────┐  ┌──────────┐ │ │
│  │  │ Storage │  │Ingestion │  │ Retrieval │  │   CRUD   │ │ │
│  │  │  (GCS)  │  │ Service  │  │  Service  │  │ Service  │ │ │
│  │  └────┬────┘  └────┬─────┘  └─────┬─────┘  └────┬─────┘ │ │
│  └───────┼────────────┼──────────────┼─────────────┼───────┘ │
│          │            │              │             │         │
│          ▼            ▼              ▼             ▼         │
│   ┌──────────┐  ┌──────────────┐  ┌────────┐  ┌──────────┐  │
│   │   GCS    │  │ Vertex AI    │  │ Gemini │  │ Database │  │
│   │  Bucket  │  │ Search       │  │ Model  │  │(Postgres)│  │
│   └──────────┘  └──────────────┘  └────────┘  └──────────┘  │
│                                                              │
└─────────────────────────────────────────────────────────────┘
```

---

## Files Changed

### Modified Files (Existing)

| File | Changes |
|------|---------|
| `app/main.py` | Added RAG router imports and registration |
| `app/models/__init__.py` | Exported new RAG models |
| `app/schemas/__init__.py` | Exported new RAG schemas |
| `packages/requirements.txt` | Added GCP dependencies, YAML, multipart support |
| `deployment/prod.example.env` | Added RAG configuration section |
| `Dockerfile` | Updated for new dependencies |

### New Files Created

#### Core Configuration

| File | Purpose |
|------|---------|
| `config.yaml` | Centralized YAML configuration for all environments |
| `app/core/config_loader.py` | YAML parser with environment variable overrides |
| `app/core/rag_config.py` | RAG-specific configuration singleton |

#### Database Layer

| File | Purpose |
|------|---------|
| `app/models/rag.py` | SQLAlchemy models: `ProjectConfig`, `IngestJob`, `DocumentMetadata` |
| `alembic/versions/924fef7f8f1d_add_rag_tables.py` | Database migration for RAG tables |

#### Service Layer

| File | Purpose |
|------|---------|
| `app/services/rag/__init__.py` | Service exports |
| `app/services/rag/storage.py` | GCS operations (upload, delete, signed URLs) |
| `app/services/rag/ingestion.py` | Document ingestion pipeline |
| `app/services/rag/retrieval.py` | Search + Gemini answer generation |
| `app/services/rag/crud.py` | Database CRUD operations |

#### Router Layer (API Endpoints)

| File | Purpose |
|------|---------|
| `app/routers/rag/__init__.py` | Router exports |
| `app/routers/rag/router.py` | Main RAG endpoints (ingest, query, documents) |
| `app/routers/rag/admin.py` | Project configuration management |

#### Schemas (Pydantic Models)

| File | Purpose |
|------|---------|
| `app/schemas/rag.py` | Database model schemas |
| `app/schemas/rag_api.py` | API request/response schemas |

#### Tests

| File | Purpose |
|------|---------|
| `tests/core/test_config_loader.py` | Config loader unit tests |
| `tests/core/test_rag_config.py` | RAG config unit tests |
| `tests/services/rag/test_storage.py` | GCS service tests |
| `tests/services/rag/test_ingestion.py` | Ingestion service tests |
| `tests/services/rag/test_retrieval.py` | Retrieval service tests |
| `tests/services/rag/test_crud.py` | CRUD operations tests |
| `tests/routers/rag/test_rag_router.py` | RAG router endpoint tests |
| `tests/routers/rag/test_admin_router.py` | Admin router endpoint tests |
| `tests/mocks/gcp_mocks.py` | Mock GCP clients for testing |

---

## API Endpoints

### RAG Operations (`/api/rag`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/rag/ingest` | Upload and index a document |
| `POST` | `/api/rag/query` | Query RAG with agent-filtered search |
| `GET` | `/api/rag/jobs/{job_id}` | Check ingestion job status |
| `POST` | `/api/rag/documents/list` | List documents by agent |
| `DELETE` | `/api/rag/documents/{doc_uuid}` | Soft-delete a document |

### Admin Operations (`/api/rag/admin`)

| Method | Endpoint | Description |
|--------|----------|-------------|
| `POST` | `/api/rag/admin/projects` | Create project → data store mapping |
| `GET` | `/api/rag/admin/projects/{project_id}` | Get project config |
| `PUT` | `/api/rag/admin/projects/{project_id}` | Update project config |
| `DELETE` | `/api/rag/admin/projects/{project_id}` | Delete project config |

---

## Database Schema

### `rag_project_configs`
Maps logical projects to Vertex AI Search data stores.

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer (PK) | Auto-increment ID |
| `project_id` | String (unique) | Tenant project identifier |
| `gcp_data_store_id` | String | Vertex AI Search data store ID |
| `created_at` | DateTime | Creation timestamp |
| `updated_at` | DateTime | Last update timestamp |

### `rag_ingest_jobs`
Tracks document ingestion operations.

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer (PK) | Auto-increment ID |
| `job_id` | String (unique) | Vertex operation name |
| `project_id` | String (FK) | References project config |
| `agent_id` | String | Agent identifier |
| `status` | String | pending/processing/completed/failed |
| `document_count` | Integer | Number of documents |
| `error_message` | Text | Error details if failed |
| `created_at` | DateTime | Job creation time |
| `completed_at` | DateTime | Job completion time |

### `rag_documents`
Metadata for indexed documents.

| Column | Type | Description |
|--------|------|-------------|
| `id` | Integer (PK) | Auto-increment ID |
| `doc_uuid` | String (unique) | Document UUID |
| `project_id` | String (FK) | References project config |
| `agent_id` | String | Agent identifier |
| `original_filename` | String | Original file name |
| `gcs_uri` | String | GCS storage location |
| `mime_type` | String | File MIME type |
| `file_size_bytes` | BigInteger | File size |
| `ingest_job_id` | Integer (FK) | References ingest job |
| `created_at` | DateTime | Upload timestamp |
| `deleted_at` | DateTime | Soft delete timestamp |

---

## Data Flows

### Ingestion Flow

```
1. POST /api/rag/ingest (file + project_id + agent_id)
       │
       ▼
2. Validate file type and size
       │
       ▼
3. Lookup project config → get data_store_id
       │
       ▼
4. Generate UUID for document
       │
       ▼
5. Upload file to GCS: gs://bucket/raw/{project}/{agent}/{uuid}
       │
       ▼
6. Create JSONL manifest with metadata (agent_id, project_id)
       │
       ▼
7. Upload manifest to GCS: gs://bucket/manifests/{project}/{uuid}.jsonl
       │
       ▼
8. Trigger Vertex AI Search ImportDocuments API
       │
       ▼
9. Record IngestJob and DocumentMetadata in database
       │
       ▼
10. Return job_id and doc_uuid
```

### Query Flow

```
1. POST /api/rag/query (query + project_id + agent_id)
       │
       ▼
2. Lookup project config → get data_store_id
       │
       ▼
3. Search Vertex AI with filter: agent_id="{agent_id}"
       │
       ▼
4. Extract context snippets and citations from results
       │
       ▼
5. Build prompt with context for Gemini
       │
       ▼
6. Generate answer using Gemini model
       │
       ▼
7. Return answer + citations + context
```

---

## Configuration

### Environment Variables

| Variable | Description | Required |
|----------|-------------|----------|
| `GCS_BUCKET_NAME` | GCS bucket for documents | Yes |
| `GCP_PROJECT_ID` | Google Cloud project ID | Yes |
| `GCP_LOCATION` | Vertex AI Search location | No (default: `global`) |
| `GEMINI_LOCATION` | Gemini model location | No (default: `us-central1`) |
| `GEMINI_MODEL` | Gemini model name | No (default: `gemini-1.5-flash-001`) |
| `APP_ENV` | Environment: development/test/production | No (default: `development`) |

### config.yaml Structure

```yaml
environments:
  development:
    rag:
      gcs_bucket_name: dev-rag-bucket
      gcp_project_id: your-dev-project-id
      gcp_location: global
      gemini_location: us-central1
      gemini_model: gemini-1.5-flash-001
      max_file_size_mb: 10
      allowed_file_types: [pdf, txt, docx, xlsx, pptx]
```

---

## Dependencies Added

```txt
# Google Cloud - RAG Infrastructure
google-cloud-storage>=2.10.0
google-cloud-discoveryengine>=0.11.0
google-cloud-aiplatform>=1.38.0
vertexai>=1.38.0

# Configuration Management
pyyaml>=6.0.1

# File Upload Support
python-multipart>=0.0.6

# Authentication (optional - for Keycloak integration)
python-keycloak==3.9.0
python-jose[cryptography]==3.3.0
cryptography==42.0.0
httpx==0.27.0
```

---

## Key Implementation Details

### Multi-Tenant Isolation

Documents are tagged with `agent_id` in the JSONL manifest:

```json
{
  "id": "uuid-here",
  "structData": {
    "agent_id": "sales_bot",
    "project_id": "acme_corp",
    "original_filename": "product_catalog.pdf"
  },
  "content": {
    "mimeType": "application/pdf",
    "uri": "gs://bucket/raw/acme_corp/sales_bot/uuid.pdf"
  }
}
```

During search, a filter is applied: `agent_id: "sales_bot"` ensuring Agent A cannot see Agent B's documents.

### Singleton Services

All services use singleton patterns with factory functions:
- `get_storage_service()` → `GCSStorageService`
- `get_ingestion_service()` → `IngestionService`
- `get_retrieval_service()` → `RetrievalService`

### Error Handling

- Ingestion failures trigger rollback (delete uploaded GCS files)
- All endpoints return appropriate HTTP status codes
- Detailed error messages for debugging

---

## Testing Strategy

| Layer | Mock Strategy | Coverage |
|-------|---------------|----------|
| Config | Environment variables | Config loading, validation |
| CRUD | In-memory SQLite | All database operations |
| Services | Mock GCP clients | Storage, Ingestion, Retrieval |
| Routers | Mock services + TestClient | All endpoints |

### Running Tests

```bash
# Run all tests
pytest tests/

# Run RAG-specific tests
pytest tests/services/rag/ tests/routers/rag/

# Run with coverage
pytest --cov=app tests/
```

---

## Next Steps

1. **Commit Changes**: Stage and commit all unstaged changes
2. **Run Migrations**: `make migrate-up` to create database tables
3. **Configure GCP**: Set up Vertex AI Search data store with filterable `agent_id` schema
4. **Deploy**: Update Cloud Run configuration with new environment variables
5. **Frontend**: Build UI for document upload and chat interface

---

## Related Documentation

- `RAG_SETUP_GUIDE.md` - Detailed setup instructions
- `KEYCLOAK_SETUP_GUIDE.md` - Optional authentication setup
- `deployment/README.md` - Deployment instructions

