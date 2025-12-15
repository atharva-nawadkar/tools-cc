# tests/mocks/gcp_mocks.py
from unittest.mock import MagicMock


class MockStorageClient:
    """Mock Google Cloud Storage client."""
    
    def __init__(self):
        self.buckets = {}
    
    def bucket(self, bucket_name):
        if bucket_name not in self.buckets:
            self.buckets[bucket_name] = MockBucket(bucket_name)
        return self.buckets[bucket_name]


class MockBucket:
    """Mock GCS bucket."""
    
    def __init__(self, name):
        self.name = name
        self.blobs = {}
    
    def blob(self, path):
        if path not in self.blobs:
            self.blobs[path] = MockBlob(path)
        return self.blobs[path]


class MockBlob:
    """Mock GCS blob."""
    
    def __init__(self, name):
        self.name = name
        self.content = None
        self.content_type = None
    
    def upload_from_string(self, content, content_type):
        self.content = content
        self.content_type = content_type
    
    def exists(self):
        return self.content is not None
    
    def delete(self):
        self.content = None
    
    def generate_signed_url(self, version, expiration, method):
        """Mock signed URL generation."""
        return f"https://storage.googleapis.com/mock-bucket/{self.name}?signature=mock"


class MockDocumentServiceClient:
    """Mock Vertex AI Document Service."""
    
    def branch_path(self, project, location, data_store, branch):
        return f"projects/{project}/locations/{location}/dataStores/{data_store}/branches/{branch}"
    
    def import_documents(self, request):
        operation = MagicMock()
        operation.operation.name = "test_operation_123"
        return operation


class MockSearchServiceClient:
    """Mock Vertex AI Search Service."""
    
    def serving_config_path(self, project, location, data_store, serving_config):
        return f"projects/{project}/locations/{location}/dataStores/{data_store}/servingConfigs/{serving_config}"
    
    def search(self, request):
        # Return mock search results with sample data
        mock_result = MagicMock()
        mock_result.results = []
        
        # Create a mock result with snippet
        mock_doc_result = MagicMock()
        mock_doc_result.document.derived_struct_data = {
            'title': 'test_document.pdf',
            'snippets': [
                {'snippet': 'This is a test snippet from the document.'}
            ]
        }
        mock_result.results.append(mock_doc_result)
        
        return mock_result


class MockGenerativeModel:
    """Mock Gemini GenerativeModel."""
    
    def __init__(self, model_name):
        self.model_name = model_name
    
    def generate_content(self, prompt, generation_config=None):
        response = MagicMock()
        response.text = "This is a mock answer based on the context."
        return response



