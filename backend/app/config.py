from pathlib import Path
from typing import List, Set
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment or defaults."""

    # Project metadata
    PROJECT_NAME: str = "Enterprise Document Intelligence"
    PROJECT_VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    DEBUG: bool = True
    ENVIRONMENT: str = "development"

    # Base directory paths
    BASE_DIR: Path = Path(__file__).resolve().parent.parent.parent
    DATA_DIR: Path = BASE_DIR / "data"
    UPLOAD_DIR: Path = DATA_DIR / "uploads"
    PROCESSED_DIR: Path = DATA_DIR / "processed"
    EXPORT_DIR: Path = DATA_DIR / "exports"
    SAMPLE_DIR: Path = DATA_DIR / "samples"

    # Database configuration
    DATABASE_URL: str = f"sqlite:///{(BASE_DIR / 'data' / 'enterprise_doc.db').as_posix()}"

    # Ingestion / File Constraints
    MAX_UPLOAD_SIZE_BYTES: int = 50 * 1024 * 1024  # 50 MB
    ALLOWED_EXTENSIONS: Set[str] = {"pdf", "png", "jpg", "jpeg", "tiff", "tif"}
    PDF_RENDER_DPI: int = 200
    MAX_PAGES_PER_DOCUMENT: int = 15

    # Model & Extraction Configuration
    # Options: "mock", "qwen_vl", "layoutlm", "remote_api"
    DEFAULT_MODEL_BACKEND: str = "mock"
    FALLBACK_MODEL_BACKEND: str = "mock"
    MODEL_NAME_QWEN: str = "Qwen/Qwen2.5-VL-3B-Instruct"
    MODEL_NAME_LAYOUTLM: str = "microsoft/layoutlmv3-base"

    # Confidence Thresholds
    CONFIDENCE_AUTO_ACCEPT: float = 0.90
    CONFIDENCE_FALLBACK: float = 0.60

    # CORS
    CORS_ORIGINS: List[str] = ["*"]

    # Optional Remote API configuration
    REMOTE_VLM_API_KEY: str = ""
    REMOTE_VLM_BASE_URL: str = "https://api.openai.com/v1"
    REMOTE_VLM_MODEL: str = "gpt-4o-mini"

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    def ensure_directories(self) -> None:
        """Create necessary project data directories if they do not exist."""
        for path in [self.DATA_DIR, self.UPLOAD_DIR, self.PROCESSED_DIR, self.EXPORT_DIR, self.SAMPLE_DIR]:
            path.mkdir(parents=True, exist_ok=True)


settings = Settings()
