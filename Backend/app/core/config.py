import os 
from dataclasses import dataclass,field
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


BACKEND_DIR=Path(__file__).resolve().parents[2] #backend/app/core
PROJECT_ROOT=BACKEND_DIR.parent


load_dotenv(PROJECT_ROOT/".env")
load_dotenv(BACKEND_DIR/".env")


def _parse_cors_origins(raw: str) -> list[str]:
    return[origin.strip() for origin in raw.split(",") if origin.strip()]


def _default_sqlite_url()->str:
    db_file=(BACKEND_DIR/"data"/"golpogpt.db").as_posix() #independent os
    return f"sqlite:///{db_file}"


@dataclass(frozen=True)
class Settings:
    # Application metadata
    APP_NAME: str = os.getenv("APP_NAME", "GolpoGPT API")
    APP_VERSION: str = os.getenv("APP_VERSION", "0.1.0")
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()

    # CORS
    CORS_ORIGINS: list[str] = field(
        default_factory=lambda: _parse_cors_origins( os.getenv("CORS_ORIGINS", "http://localhost:8501,http://127.0.0.1:8501") )   
    )


    # Model & weights paths
    WEIGHTS_DIR: Path = Path(os.getenv("WEIGHTS_DIR", str(BACKEND_DIR / "weights")))
    MODEL_DEVICE: Optional[str] = os.getenv("MODEL_DEVICE") or None

    # Generation defaults & safety limits
    DEFAULT_MAX_NEW_TOKENS: int = int(os.getenv("DEFAULT_MAX_NEW_TOKENS", "120"))
    MAX_NEW_TOKENS_LIMIT: int = int(os.getenv("MAX_NEW_TOKENS_LIMIT", "512"))
    DEFAULT_TEMPERATURE: float = float(os.getenv("DEFAULT_TEMPERATURE", "0.8"))
    DEFAULT_TOP_K: int = int(os.getenv("DEFAULT_TOP_K", "50"))

    # Database (used in Phase 2)
    DATABASE_URL: str = os.getenv("DATABASE_URL") or _default_sqlite_url()

    # Auth / JWT (used in Phase 3)
    SECRET_KEY: str = os.getenv("SECRET_KEY", "dev-only-change-this-secret-key")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    ACCESS_TOKEN_EXPIRE_MINUTES: int = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60"))

    @property
    def model_config_path(self) -> Path:
        return self.WEIGHTS_DIR / "model_config.json"

    @property
    def model_weights_path(self) -> Path:
        return self.WEIGHTS_DIR / "golpo_gpt_weights.pt"

    @property
    def merges_path(self) -> Path:
        return self.WEIGHTS_DIR / "merged_rules.json"

    @property
    def vocab_path(self) -> Path:
        return self.WEIGHTS_DIR / "vocab.json"

#single shared instance imported across the backend
settings=Settings()
