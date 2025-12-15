# app/core/config_loader.py
import os
import yaml
from pathlib import Path
from typing import Any, Optional


class ConfigLoader:
    """Loads configuration from YAML with environment variable overrides."""
    
    def __init__(self, config_path: str = "config.yaml"):
        self.config_path = Path(config_path)
        self.config_data = self._load_yaml()
        self.environment = self._get_environment()
    
    def _load_yaml(self) -> dict:
        """Load and parse config.yaml file."""
        if not self.config_path.exists():
            raise FileNotFoundError(f"Config file not found: {self.config_path}")
        
        with open(self.config_path, 'r') as f:
            return yaml.safe_load(f)
    
    def _get_environment(self) -> str:
        """Determine current environment from APP_ENV or default."""
        env = os.getenv("APP_ENV", self.config_data.get("default_environment", "development"))
        return env.lower()
    
    def get(self, key_path: str, default: Any = None) -> Any:
        """
        Get configuration value with environment variable override.
        
        Args:
            key_path: Dot-separated path (e.g., 'rag.gcs_bucket_name')
            default: Default value if not found
        
        Returns:
            Configuration value (env var takes precedence over YAML)
        
        Example:
            config.get('rag.max_file_size_mb')  # Checks MAX_FILE_SIZE_MB env var first
        """
        # Convert key_path to environment variable name
        env_var = key_path.upper().replace('.', '_')
        
        # Check environment variable first
        env_value = os.getenv(env_var)
        if env_value is not None:
            return self._parse_env_value(env_value)
        
        # Fall back to YAML configuration
        try:
            keys = key_path.split('.')
            value = self.config_data['environments'][self.environment]
            for key in keys:
                value = value[key]
            return value
        except (KeyError, TypeError):
            return default
    
    @staticmethod
    def _parse_env_value(value: str) -> Any:
        """Parse environment variable string to appropriate type."""
        # Handle common types
        if value.lower() in ('true', 'yes', '1'):
            return True
        if value.lower() in ('false', 'no', '0'):
            return False
        if value.lower() in ('null', 'none', ''):
            return None
        # Try integer
        try:
            return int(value)
        except ValueError:
            pass
        # Try float
        try:
            return float(value)
        except ValueError:
            pass
        # Return as string
        return value


# Global singleton
config_loader = ConfigLoader()



