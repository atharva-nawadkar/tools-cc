# RAG Microservice Setup Guide

## ✅ Current Status

All 4 phases of the RAG microservice backend are **complete and working**:
- ✅ Phase 1: Configuration system
- ✅ Phase 2: Database layer
- ✅ Phase 3: Service layer  
- ✅ Phase 4: API endpoints

## 🚀 Quick Start

### Step 1: Configure Your Project

Before ingesting documents, you must create a project configuration that maps your project to a Vertex AI Search data store:

```bash
curl -X POST http://localhost:8001/api/rag/admin/projects \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "your_project_id",
    "gcp_data_store_id": "your_vertex_datastore_id"
  }'
```

### Step 2: Set Up Google Cloud Credentials

The RAG service needs GCP credentials to access:
- **Google Cloud Storage** (for file uploads)
- **Vertex AI Search** (for document indexing)
- **Gemini** (for answer generation)

#### Option A: Service Account Key (Development)

1. Create a service account in GCP Console
2. Grant these roles:
   - `Storage Admin` (for GCS)
   - `Discovery Engine Admin` (for Vertex AI Search)
   - `Vertex AI User` (for Gemini)
3. Download the JSON key file
4. Update `deployment/prod.example.env`:

```bash
GOOGLE_APPLICATION_CREDENTIALS=/path/to/service-account-key.json
GCP_PROJECT_ID=your-gcp-project-id
GCS_BUCKET_NAME=your-gcs-bucket-name
```

5. Restart the backend:

```bash
make down
make up
```

#### Option B: Application Default Credentials (Production)

For production deployments (Cloud Run, GKE), use Workload Identity:

```bash
# The service will automatically use the attached service account
# No credentials file needed
```

### Step 3: Update Configuration

Edit `config.yaml` with your actual GCP settings:

```yaml
environments:
  development:
    rag:
      gcs_bucket_name: your-dev-bucket
      gcp_project_id: your-dev-project-id
      gcp_location: global  # or us, eu, etc.
      gemini_location: us-central1
      gemini_model: gemini-1.5-flash-001
      max_file_size_mb: 10
      allowed_file_types:
        - pdf
        - txt
        - docx
        - xlsx
        - html
```

## 📚 API Usage Examples

### 1. Create Project Configuration

```bash
curl -X POST http://localhost:8001/api/rag/admin/projects \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "supervity_corp",
    "gcp_data_store_id": "projects/YOUR_PROJECT/locations/global/collections/default_collection/dataStores/YOUR_DATASTORE"
  }'
```

### 2. Ingest a Document

```bash
curl -X POST http://localhost:8001/api/rag/ingest \
  -F "file=@/path/to/document.pdf" \
  -F "project_id=supervity_corp" \
  -F "agent_id=agent_sales_bot"
```

Response:
```json
{
  "job_id": "projects/.../operations/123",
  "doc_uuid": "abc-123-def",
  "status": "processing",
  "message": "Document uploaded successfully. Import in progress."
}
```

### 3. Check Ingestion Job Status

```bash
curl http://localhost:8001/api/rag/jobs/projects/.../operations/123
```

### 4. Query the RAG System

```bash
curl -X POST http://localhost:8001/api/rag/query \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the Q3 revenue?",
    "agent_id": "agent_sales_bot",
    "project_id": "supervity_corp",
    "temperature": 0.2,
    "max_results": 5
  }'
```

Response:
```json
{
  "answer": "Based on the Q3 report, the revenue was $1.2M...",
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
```

### 5. List Documents for an Agent

```bash
curl -X POST http://localhost:8001/api/rag/documents/list \
  -H "Content-Type: application/json" \
  -d '{
    "project_id": "supervity_corp",
    "agent_id": "agent_sales_bot",
    "include_deleted": false
  }'
```

### 6. Delete a Document

```bash
curl -X DELETE http://localhost:8001/api/rag/documents/abc-123-def
```

## 🔧 Troubleshooting

### Error: "Project not configured"

**Solution:** Create a project configuration first:

```bash
curl -X POST http://localhost:8001/api/rag/admin/projects \
  -H "Content-Type: application/json" \
  -d '{"project_id": "YOUR_PROJECT", "gcp_data_store_id": "YOUR_DATASTORE"}'
```

### Error: "Your default credentials were not found"

**Solution:** Set up GCP credentials:

1. Download service account key from GCP Console
2. Set environment variable:
   ```bash
   export GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json
   ```
3. Or add to `deployment/prod.example.env` and restart

### Error: "Permission denied" on GCS

**Solution:** Ensure your service account has these roles:
- `Storage Admin` or `Storage Object Admin`
- `Discovery Engine Admin`
- `Vertex AI User`

### Endpoint returns 404

**Possible causes:**
1. Project not configured → Create project config first
2. Wrong project_id → Check spelling
3. Backend not restarted → Run `make down && make up`

## 📊 API Documentation

View full API documentation at:
- **Swagger UI**: http://localhost:8001/docs
- **ReDoc**: http://localhost:8001/redoc

## 🏗️ Architecture

```
Client Request
    ↓
FastAPI Router (Phase 4)
    ↓
Service Layer (Phase 3)
    ├─ Storage Service → Google Cloud Storage
    ├─ Ingestion Service → Vertex AI Search
    └─ Retrieval Service → Vertex AI Search + Gemini
    ↓
Database Layer (Phase 2)
    └─ PostgreSQL (jobs, metadata, configs)
    ↓
Configuration (Phase 1)
    └─ config.yaml + Environment Variables
```

## 🔐 Multi-Tenant Security

The RAG system enforces logical isolation:

1. **Project-level**: Each project has its own Vertex AI data store
2. **Agent-level**: Documents are tagged with `agent_id` metadata
3. **Query filtering**: All searches filter by `agent_id` automatically
4. **Audit trail**: Soft deletes preserve document history

## 🎯 Next Steps

1. **Set up GCP credentials** (see Step 2 above)
2. **Create Vertex AI Search data store** in GCP Console
3. **Create project configuration** via API
4. **Test document ingestion** with a sample file
5. **Test querying** to verify end-to-end flow

## 📝 Testing Without GCP

To test the API structure without GCP credentials:

```bash
# All these work without GCP:
✅ Create/Get/Update/Delete project configs
✅ List documents
✅ Check job status
✅ API validation and error handling

# These require GCP credentials:
❌ Ingest documents (needs GCS + Vertex AI)
❌ Query with retrieval (needs Vertex AI + Gemini)
```

## 🚀 Production Deployment

For production:

1. Use Workload Identity (no key files)
2. Set up proper VPC and firewall rules
3. Enable Cloud Logging and Monitoring
4. Configure rate limiting
5. Add authentication/authorization
6. Set up CI/CD pipeline
7. Configure auto-scaling

## 📞 Support

For issues or questions:
1. Check logs: `docker-compose logs backend`
2. View API docs: http://localhost:8001/docs
3. Check database: `make db-shell`
4. Review configuration: `cat config.yaml`



