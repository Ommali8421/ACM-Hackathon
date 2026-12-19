"""Application configuration using Pydantic Settings."""
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""
    
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )
    
    # Application
    app_env: str = "development"
    
    # Storage Backend
    storage_backend: str = "memory"  # memory | sql
    
    # Database
    database_url: str = "sqlite:///./data_trust.db"
    
    # CORS
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    
    # API
    api_v1_prefix: str = "/api/v1"
    api_title: str = "Enterprise Data Trust & Autonomous Ops API"
    api_version: str = "1.0.0"
    
    # Logging
    log_level: str = "INFO"
    
    @property
    def cors_origins_list(self) -> list[str]:
        """Parse CORS origins string into list."""
        return [origin.strip() for origin in self.cors_origins.split(",")]


# Global settings instance
settings = Settings()
