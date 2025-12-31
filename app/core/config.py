from pydantic_settings import BaseSettings
from typing import List
from pathlib import Path

class Settings(BaseSettings):
    PROJECT_NAME: str = "Dear Diary"
    API_V1_STR: str = "/api/v1"
    SECRET_KEY: str = "your-secret-key-here-change-in-production-use-a-strong-random-key"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # JSON Storage
    JSON_STORAGE_PATH: str = "test_data/diary_entries.json"
    
    # Voice settings
    VOICE_UPLOAD_DIR: str = "uploads/voice"
    MAX_VOICE_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
    ALLOWED_AUDIO_FORMATS: List[str] = [".mp3", ".wav", ".m4a", ".ogg"]
    
    # AI Settings
    OPENAI_API_KEY: str = ""  # Set your OpenAI API key
    EMBEDDING_MODEL: str = "text-embedding-ada-002"
    
    # CORS
    CORS_ORIGINS: List[str] = ["*"]
    
    @property
    def json_storage_path_absolute(self) -> Path:
        """Get absolute path for JSON storage"""
        return Path(self.JSON_STORAGE_PATH).resolve()
    
    @property
    def voice_upload_dir_absolute(self) -> Path:
        """Get absolute path for voice uploads"""
        return Path(self.VOICE_UPLOAD_DIR).resolve()
    
    class Config:
        env_file = ".env"
        case_sensitive = True

settings = Settings()