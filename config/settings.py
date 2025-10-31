"""
Configuration management with environment variables.
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings."""
    
    # Ollama Configuration
    ollama_url: str = Field(default="http://localhost:11434", env="OLLAMA_URL")
    default_model: str = Field(default="llava:7b", env="NEXUS_MODEL")
    
    # Agent Configuration
    max_steps: int = Field(default=20, env="NEXUS_MAX_STEPS")
    enable_guardrails: bool = Field(default=True, env="NEXUS_ENABLE_GUARDRAILS")
    enable_memory: bool = Field(default=True, env="NEXUS_ENABLE_MEMORY")
    
    # Vision Configuration
    screenshot_width: int = Field(default=1280, env="NEXUS_SCREENSHOT_WIDTH")
    screenshot_quality: int = Field(default=85, env="NEXUS_SCREENSHOT_QUALITY")
    
    # Controller Configuration
    action_delay: float = Field(default=0.5, env="NEXUS_ACTION_DELAY")
    typing_interval: float = Field(default=0.05, env="NEXUS_TYPING_INTERVAL")
    
    # Safety Configuration
    max_actions_per_minute: int = Field(default=60, env="NEXUS_MAX_ACTIONS_PER_MINUTE")
    enable_failsafe: bool = Field(default=True, env="NEXUS_ENABLE_FAILSAFE")
    
    # Logging
    log_level: str = Field(default="INFO", env="NEXUS_LOG_LEVEL")
    log_file: Optional[str] = Field(default="nexus.log", env="NEXUS_LOG_FILE")
    
    # API Configuration (for REST API)
    api_host: str = Field(default="0.0.0.0", env="NEXUS_API_HOST")
    api_port: int = Field(default=8000, env="NEXUS_API_PORT")
    api_key: Optional[str] = Field(default=None, env="NEXUS_API_KEY")
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()