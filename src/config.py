"""Configuration management."""
from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """Application settings."""
    
    # API Keys
    openai_api_key: str
    deepgram_api_key: str
    elevenlabs_api_key: str
    
    # Redis
    redis_host: str = "localhost"
    redis_port: int = 6379
    redis_db: int = 0
    redis_password: str = ""
    
    # Database
    database_url: str
    
    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    debug: bool = False
    
    # Performance
    max_workers: int = 4
    session_ttl: int = 1800
    response_timeout: int = 5000
    
    # Voice
    stt_language_auto_detect: bool = True
    tts_voice_en: str = "rachel"
    tts_voice_hi: str = "hindi_female"
    tts_voice_ta: str = "tamil_female"
    
    class Config:
        env_file = ".env"
        case_sensitive = False


@lru_cache()
def get_settings() -> Settings:
    """Get cached settings instance."""
    return Settings()
