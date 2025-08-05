"""Configuration for Clio SDK"""

from typing import Optional


class Config:
    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.clio.dev",
        retry_attempts: int = 3,
        raise_on_error: bool = False,
        timeout: int = 30
    ):
        self.api_key = api_key
        self.base_url = base_url.rstrip('/')
        self.retry_attempts = retry_attempts
        self.raise_on_error = raise_on_error
        self.timeout = timeout
        
        # Validate configuration
        if not api_key:
            raise ValueError("API key is required")
        
        if not api_key.startswith("clio_"):
            raise ValueError("Invalid API key format")
    
    @property
    def headers(self) -> dict:
        """Get headers for API requests"""
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }