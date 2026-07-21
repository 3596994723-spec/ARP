import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

class Settings:
    API_PREFIX: str = "/api/v1"
    API_V1_PREFIX: str = "/api/v1"
    PROJECT_NAME: str = "审报通"
    VERSION: str = "1.0.0"
    
    DATABASE_URL: str = f"sqlite:///{BASE_DIR / 'data' / 'shenbaotong.db'}"
    
    CORS_ORIGINS: list = ["http://localhost:5173", "http://127.0.0.1:5173"]
    
    MAX_FILE_SIZE_MB: int = 50
    MAX_FILE_SIZE: int = 50 * 1024 * 1024
    ALLOWED_EXTENSIONS: list = ["xlsx", "xls", "pdf"]
    MAX_FILES_PER_TASK: int = 10
    
    UPLOAD_DIR: Path = BASE_DIR / "uploads"
    OUTPUT_DIR: Path = BASE_DIR / "output"
    DATA_DIR: Path = BASE_DIR / "data"
    
    LLM_ENABLED: bool = False
    LLM_MODEL_NAME: str = "doubao-pro"
    
    AUTH_ENABLED: bool = False
    SECRET_KEY: str = "shenbaotong-secret-key-2025"
    
    @classmethod
    def init_dirs(cls):
        for d in [cls.UPLOAD_DIR, cls.OUTPUT_DIR, cls.DATA_DIR]:
            d.mkdir(parents=True, exist_ok=True)

settings = Settings()
