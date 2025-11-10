"""
Configuration and Settings Manager
Handles environment variables and application configuration
"""

import os
from typing import Optional
from dataclasses import dataclass


@dataclass
class AppConfig:
    """Application configuration settings"""
    openai_api_key: Optional[str] = None
    altibbi_url: Optional[str] = None
    altibbi_token: Optional[str] = None
    qdrant_api_key: Optional[str] = None
    app_username: Optional[str] = None
    app_password: Optional[str] = None
    
    # Database settings
    milvus_host: str = "localhost"
    milvus_port: str = "19530"
    qdrant_url: str = "http://localhost:6333"
    
    # Model settings
    openai_model: str = "gpt-4o-mini"
    max_tokens: int = 1000
    temperature: float = 0.2
    
    # UI settings
    page_title: str = "Altibbi RAG System | Internal Demo"
    page_icon: str = "🏥"
    
    @classmethod
    def from_env(cls) -> 'AppConfig':
        """Load configuration from environment variables"""
        return cls(
            openai_api_key=os.getenv('OPENAI_API_KEY'),
            altibbi_url=os.getenv('ALTIBBI_URL'),
            altibbi_token=os.getenv('ALTIBBI_TOKEN'),
            qdrant_api_key=os.getenv('QDRANT_API_KEY'),
            app_username=os.getenv('APP_USERNAME'),
            app_password=os.getenv('APP_PASSWORD'),
        )
    
    def is_fully_configured(self) -> bool:
        """Check if all required settings are present"""
        return all([
            self.openai_api_key,
            self.altibbi_url,
            self.altibbi_token
        ])
    
    def get_missing_configs(self) -> list[str]:
        """Return list of missing configuration items"""
        missing = []
        if not self.openai_api_key:
            missing.append("OpenAI API Key")
        if not self.altibbi_url:
            missing.append("Altibbi URL")
        if not self.altibbi_token:
            missing.append("Altibbi Token")
        return missing


def load_env_file(env_path: Optional[str] = None):
    """Load environment variables from .env file"""
    try:
        from dotenv import load_dotenv
        load_dotenv(env_path)
    except ImportError:
        # Manual .env loading as fallback
        if env_path is None:
            env_path = os.path.join(
                os.path.dirname(os.path.dirname(os.path.dirname(__file__))), 
                '.env'
            )
        
        if os.path.exists(env_path):
            with open(env_path, 'r') as f:
                for line in f:
                    if line.strip() and not line.startswith('#') and '=' in line:
                        key, value = line.strip().split('=', 1)
                        os.environ[key] = value


def clear_proxy_settings():
    """Clear proxy environment variables that might interfere"""
    proxy_vars = [
        'HTTP_PROXY', 'HTTPS_PROXY', 
        'http_proxy', 'https_proxy', 
        'ALL_PROXY', 'all_proxy'
    ]
    for var in proxy_vars:
        if var in os.environ:
            del os.environ[var]
