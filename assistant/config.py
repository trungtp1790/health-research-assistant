"""
Configuration management for Health Research Assistant.
"""
import os
from typing import Optional
from pydantic import BaseModel, Field, validator
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


class Settings(BaseModel):
    """Application settings with comprehensive validation."""
    
    # API Keys
    google_generative_ai_api_key: str = Field(..., env="GOOGLE_GENERATIVE_AI_API_KEY")
    ncbi_email: str = Field(..., env="NCBI_EMAIL")
    ncbi_api_key: Optional[str] = Field(None, env="NCBI_API_KEY")
    
    # Model Configuration
    gemini_model: str = Field("gemini-2.5-flash", env="GEMINI_MODEL")
    
    # Database Configuration
    memory_db_path: str = Field(".memory/graph_memory.db", env="MEMORY_DB")
    
    # Search Configuration
    max_web_results: int = Field(5, ge=1, le=20, env="MAX_WEB_RESULTS")
    max_pubmed_results: int = Field(5, ge=1, le=20, env="MAX_PUBMED_RESULTS")
    
    # Response Configuration
    default_max_words: int = Field(160, ge=50, le=500, env="DEFAULT_MAX_WORDS")
    
    # Server Configuration
    host: str = Field("0.0.0.0", env="HOST")
    port: int = Field(8000, ge=1000, le=65535, env="PORT")
    debug: bool = Field(False, env="DEBUG")
    
    # CORS Configuration
    cors_origins: list = Field(["*"], env="CORS_ORIGINS")
    
    # Performance Configuration
    request_timeout: int = Field(30, ge=5, le=120, env="REQUEST_TIMEOUT")
    max_concurrent_requests: int = Field(10, ge=1, le=50, env="MAX_CONCURRENT_REQUESTS")
    
    # Cache Configuration
    enable_caching: bool = Field(True, env="ENABLE_CACHING")
    cache_ttl: int = Field(3600, ge=60, le=86400, env="CACHE_TTL")  # 1 hour default
    
    @validator("cors_origins", pre=True)
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v
    
    @validator("gemini_model")
    def validate_gemini_model(cls, v):
        valid_models = [
            "gemini-1.5-flash",
            "gemini-1.5-pro", 
            "gemini-2.0-flash",
            "gemini-2.5-flash"
        ]
        if v not in valid_models:
            raise ValueError(f"Invalid Gemini model. Must be one of: {valid_models}")
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
def get_settings() -> Settings:
    """Get application settings from environment variables."""
    return Settings(
        google_generative_ai_api_key=os.getenv("GOOGLE_GENERATIVE_AI_API_KEY", ""),
        ncbi_email=os.getenv("NCBI_EMAIL", ""),
        ncbi_api_key=os.getenv("NCBI_API_KEY"),
        gemini_model=os.getenv("GEMINI_MODEL", "gemini-2.5-flash"),
        memory_db_path=os.getenv("MEMORY_DB", ".memory/graph_memory.db"),
        max_web_results=int(os.getenv("MAX_WEB_RESULTS", "5")),
        max_pubmed_results=int(os.getenv("MAX_PUBMED_RESULTS", "5")),
        default_max_words=int(os.getenv("DEFAULT_MAX_WORDS", "160")),
        host=os.getenv("HOST", "0.0.0.0"),
        port=int(os.getenv("PORT", "8000")),
        debug=os.getenv("DEBUG", "false").lower() == "true",
        cors_origins=os.getenv("CORS_ORIGINS", "*").split(",") if os.getenv("CORS_ORIGINS") else ["*"]
    )

settings = get_settings()


def validate_environment() -> bool:
    """Validate that all required environment variables are set."""
    try:
        settings = get_settings()
        return bool(settings.google_generative_ai_api_key and settings.ncbi_email)
    except Exception:
        return False
