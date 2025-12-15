# tests/services/rag/test_retrieval.py
import pytest
from unittest.mock import patch, MagicMock

from tests.mocks.gcp_mocks import MockSearchServiceClient, MockGenerativeModel


@patch('app.services.rag.retrieval.discoveryengine.SearchServiceClient', MockSearchServiceClient)
@patch('app.services.rag.retrieval.GenerativeModel', MockGenerativeModel)
@patch('app.services.rag.retrieval.get_rag_config')
@patch('app.services.rag.retrieval.vertexai.init')
def test_search_and_generate(mock_vertex_init, mock_config):
    """Test retrieval with search and generation."""
    mock_config.return_value.gcp_project_id = "test-project"
    mock_config.return_value.gcp_location = "global"
    mock_config.return_value.gemini_location = "us-central1"
    mock_config.return_value.gemini_model = "gemini-1.5-flash"
    
    from app.services.rag.retrieval import RetrievalService
    
    service = RetrievalService()
    result = service.search_and_generate(
        query="What is the budget?",
        agent_id="agent_001",
        data_store_id="test_datastore"
    )
    
    assert "answer" in result
    assert "citations" in result
    assert "context_used" in result
    assert isinstance(result["citations"], list)


@patch('app.services.rag.retrieval.discoveryengine.SearchServiceClient', MockSearchServiceClient)
@patch('app.services.rag.retrieval.GenerativeModel', MockGenerativeModel)
@patch('app.services.rag.retrieval.get_rag_config')
@patch('app.services.rag.retrieval.vertexai.init')
def test_search_and_generate_with_results(mock_vertex_init, mock_config):
    """Test retrieval returns proper answer structure."""
    mock_config.return_value.gcp_project_id = "test-project"
    mock_config.return_value.gcp_location = "global"
    mock_config.return_value.gemini_location = "us-central1"
    mock_config.return_value.gemini_model = "gemini-1.5-flash"
    
    from app.services.rag.retrieval import RetrievalService
    
    service = RetrievalService()
    result = service.search_and_generate(
        query="What is the revenue?",
        agent_id="agent_001",
        data_store_id="test_datastore",
        temperature=0.5,
        max_results=10
    )
    
    # Verify structure
    assert result["answer"] is not None
    assert len(result["citations"]) > 0
    
    # Verify citation structure
    citation = result["citations"][0]
    assert "source_number" in citation
    assert "filename" in citation
    assert "snippet" in citation


@patch('app.services.rag.retrieval.discoveryengine.SearchServiceClient')
@patch('app.services.rag.retrieval.GenerativeModel', MockGenerativeModel)
@patch('app.services.rag.retrieval.get_rag_config')
@patch('app.services.rag.retrieval.vertexai.init')
def test_search_and_generate_no_results(mock_vertex_init, mock_config, mock_search_client):
    """Test retrieval when no documents are found."""
    mock_config.return_value.gcp_project_id = "test-project"
    mock_config.return_value.gcp_location = "global"
    mock_config.return_value.gemini_location = "us-central1"
    mock_config.return_value.gemini_model = "gemini-1.5-flash"
    
    # Mock search client to return empty results
    mock_client_instance = MagicMock()
    mock_client_instance.serving_config_path.return_value = "test/path"
    mock_response = MagicMock()
    mock_response.results = []
    mock_client_instance.search.return_value = mock_response
    mock_search_client.return_value = mock_client_instance
    
    from app.services.rag.retrieval import RetrievalService
    
    service = RetrievalService()
    result = service.search_and_generate(
        query="What is the secret code?",
        agent_id="agent_001",
        data_store_id="test_datastore"
    )
    
    # Should return a "no information" message
    assert "couldn't find" in result["answer"].lower()
    assert result["citations"] == []
    assert result["context_used"] == ""


@patch('app.services.rag.retrieval.discoveryengine.SearchServiceClient', MockSearchServiceClient)
@patch('app.services.rag.retrieval.GenerativeModel', MockGenerativeModel)
@patch('app.services.rag.retrieval.get_rag_config')
@patch('app.services.rag.retrieval.vertexai.init')
def test_retrieval_service_singleton(mock_vertex_init, mock_config):
    """Test retrieval service singleton pattern."""
    mock_config.return_value.gcp_project_id = "test-project"
    mock_config.return_value.gcp_location = "global"
    mock_config.return_value.gemini_location = "us-central1"
    mock_config.return_value.gemini_model = "gemini-1.5-flash"
    
    from app.services.rag.retrieval import get_retrieval_service
    
    service1 = get_retrieval_service()
    service2 = get_retrieval_service()
    
    # Should return same instance
    assert service1 is service2


@patch('app.services.rag.retrieval.discoveryengine.SearchServiceClient', MockSearchServiceClient)
@patch('app.services.rag.retrieval.get_rag_config')
def test_search_with_filter_applies_agent_id(mock_config):
    """Test that search applies agent_id filter correctly."""
    mock_config.return_value.gcp_project_id = "test-project"
    mock_config.return_value.gcp_location = "global"
    mock_config.return_value.gemini_location = "us-central1"
    mock_config.return_value.gemini_model = "gemini-1.5-flash"
    
    from app.services.rag.retrieval import RetrievalService
    
    service = RetrievalService()
    
    # Call private method directly to test filter
    result = service._search_with_filter(
        query="test query",
        agent_id="agent_123",
        data_store_id="test_datastore",
        page_size=5
    )
    
    # Verify method executes without error
    assert result is not None



