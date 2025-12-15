# app/core/rag_config.py
from typing import List, Optional
from .config_loader import config_loader


class RAGConfig:
    """RAG service configuration with YAML defaults and env overrides."""
    
    def __init__(self):
        # Required settings (must be in config.yaml or env)
        self.gcs_bucket_name: str = self._get_required("rag.gcs_bucket_name")
        self.gcp_project_id: str = self._get_required("rag.gcp_project_id")
        
        # Optional settings with defaults
        self.gcp_location: str = config_loader.get("rag.gcp_location", "global")
        self.gemini_location: str = config_loader.get("rag.gemini_location", "us-central1")
        self.gemini_model: str = config_loader.get("rag.gemini_model", "gemini-1.5-flash-001")
        self.default_data_store_id: Optional[str] = config_loader.get("rag.default_data_store_id")
        self.max_file_size_mb: int = config_loader.get("rag.max_file_size_mb", 50)
        self.allowed_file_types: List[str] = config_loader.get(
            "rag.allowed_file_types",
            ["pdf", "txt", "docx", "xlsx"]
        )
    
    @staticmethod
    def _get_required(key_path: str) -> str:
        """Get required configuration value or raise error."""
        value = config_loader.get(key_path)
        if not value:
            env_var = key_path.upper().replace('.', '_')
            raise ValueError(
                f"Required configuration '{key_path}' not found. "
                f"Set it in config.yaml or {env_var} environment variable."
            )
        return value


# Singleton instance (will be initialized when first imported)
# In production, this happens at app startup
def get_rag_config() -> RAGConfig:
    """Get RAG configuration singleton (for dependency injection)."""
    return RAGConfig()



