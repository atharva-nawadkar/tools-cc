# app/services/rag/retrieval.py
import logging
from typing import List, Dict

from google.cloud import discoveryengine_v1beta as discoveryengine
import vertexai
from vertexai.generative_models import GenerativeModel

from ...core.rag_config import get_rag_config

logger = logging.getLogger(__name__)


class RetrievalService:
    """RAG retrieval with filtered search and Gemini generation."""
    
    def __init__(self):
        config = get_rag_config()
        self.gcp_project_id = config.gcp_project_id
        self.gcp_location = config.gcp_location
        self.gemini_location = config.gemini_location
        self.gemini_model = config.gemini_model
        
        # Initialize Vertex AI for Gemini
        vertexai.init(
            project=self.gcp_project_id, 
            location=self.gemini_location
        )
        
        self.search_client = discoveryengine.SearchServiceClient()
    
    def search_and_generate(
        self,
        query: str,
        agent_id: str,
        data_store_id: str,
        temperature: float = 0.2,
        max_results: int = 5
    ) -> Dict:
        """
        Execute filtered search and generate answer.
        
        Args:
            query: User question
            agent_id: Agent identifier for filtering
            data_store_id: Vertex AI Search data store ID
            temperature: Gemini generation temperature
            max_results: Number of search results
            
        Returns:
            Dict with answer, citations, context
        """
        logger.info(f"Query: '{query}' for agent: {agent_id}")
        
        # 1. Search with agent_id filter
        search_results = self._search_with_filter(
            query, 
            agent_id, 
            data_store_id, 
            max_results
        )
        
        # 2. Extract context from results
        context, citations = self._extract_context(search_results)
        
        if not context:
            return {
                "answer": "I couldn't find any relevant information in the available documents.",
                "citations": [],
                "context_used": ""
            }
        
        # 3. Generate answer with Gemini
        answer = self._generate_answer(query, context, temperature)
        
        return {
            "answer": answer,
            "citations": citations,
            "context_used": context
        }
    
    def _search_with_filter(
        self,
        query: str,
        agent_id: str,
        data_store_id: str,
        page_size: int
    ):
        """Execute Vertex AI Search with metadata filter."""
        serving_config = self.search_client.serving_config_path(
            project=self.gcp_project_id,
            location=self.gcp_location,
            data_store=data_store_id,
            serving_config="default_config"
        )
        
        # CRITICAL: This filter enforces multi-tenant isolation
        filter_expression = f'agent_id: "{agent_id}"'
        
        request = discoveryengine.SearchRequest(
            serving_config=serving_config,
            query=query,
            filter=filter_expression,  # ← Security boundary
            page_size=page_size
        )
        
        logger.info(f"Searching with filter: {filter_expression}")
        response = self.search_client.search(request)
        
        return response
    
    def _extract_context(self, search_results) -> tuple[str, List[Dict]]:
        """Extract text context and citations from search results."""
        context_parts = []
        citations = []
        
        for i, result in enumerate(search_results.results, 1):
            # Extract document data
            doc_data = result.document.derived_struct_data
            
            # Get snippets or content
            snippets = doc_data.get('snippets', [])
            if snippets:
                snippet_text = snippets[0].get('snippet', '')
                context_parts.append(f"[Source {i}]: {snippet_text}")
                
                citations.append({
                    "source_number": i,
                    "filename": doc_data.get('title', 'Unknown'),
                    "snippet": snippet_text[:200]  # Truncate for response
                })
        
        context = "\n\n".join(context_parts)
        return context, citations
    
    def _generate_answer(
        self, 
        query: str, 
        context: str, 
        temperature: float
    ) -> str:
        """Generate answer using Gemini with retrieved context."""
        model = GenerativeModel(self.gemini_model)
        
        prompt = f"""Based on the following context, answer the question. 
If the context doesn't contain enough information, say so.

Context:
{context}

Question: {query}

Answer based ONLY on the context provided:"""
        
        response = model.generate_content(
            prompt,
            generation_config={
                "temperature": temperature,
                "max_output_tokens": 1024,
            }
        )
        
        return response.text


# Singleton
_retrieval_service = None


def get_retrieval_service() -> RetrievalService:
    """Get or create retrieval service singleton."""
    global _retrieval_service
    if _retrieval_service is None:
        _retrieval_service = RetrievalService()
    return _retrieval_service



