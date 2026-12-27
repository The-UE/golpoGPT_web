
import os
from pathlib import Path
from typing import Optional

from dotenv import load_dotenv


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_ROOT = BACKEND_DIR.parent


load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(BACKEND_DIR / ".env")


def _parse_cors_origins(raw: str) -> list[str]:
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


def _default_sqlite_url() -> str:
    db_file = (BACKEND_DIR / "data" / "golpogpt.db").as_posix()
    return f"sqlite:///{db_file}"


class Settings:

    def __init__(self):

        # Application metadata
        self.APP_NAME: str = os.getenv("APP_NAME", "GolpoGPT API")
        self.APP_VERSION: str = os.getenv("APP_VERSION", "0.1.0")
        self.ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
        self.LOG_LEVEL: str = os.getenv("LOG_LEVEL", "INFO").upper()

        # CORS
        self.CORS_ORIGINS: list[str] = _parse_cors_origins(
            os.getenv(
                "CORS_ORIGINS",
                "http://localhost:8501,http://127.0.0.1:8501"
            )
        )

        # Model & weights paths
        self.WEIGHTS_DIR: Path = Path(
            os.getenv("WEIGHTS_DIR", str(BACKEND_DIR / "weights"))
        )
        self.MODEL_DEVICE: Optional[str] = os.getenv("MODEL_DEVICE") or None

        # Generation defaults & safety limits
        self.DEFAULT_MAX_NEW_TOKENS: int = int(
            os.getenv("DEFAULT_MAX_NEW_TOKENS", "250")
        )
        self.MAX_NEW_TOKENS_LIMIT: int = int(
            os.getenv("MAX_NEW_TOKENS_LIMIT", "512")
        )
        self.DEFAULT_TEMPERATURE: float = float(
            os.getenv("DEFAULT_TEMPERATURE", "0.3")
        )
        self.DEFAULT_TOP_K: int = int(
            os.getenv("DEFAULT_TOP_K", "25")
        )

        # Database
        self.DATABASE_URL: str = (
            os.getenv("DATABASE_URL") or _default_sqlite_url()
        )

        # Auth / JWT
        self.SECRET_KEY: str = os.getenv(
            "SECRET_KEY",
            "dev-only-change-this-secret-key"
        )
        self.JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
        self.ACCESS_TOKEN_EXPIRE_MINUTES: int = int(
            os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "60")
        )

        # Admin panel (SQLAdmin at /admin)
        self.ADMIN_USERNAME: str = os.getenv("ADMIN_USERNAME", "admin")
        self.ADMIN_PASSWORD: str = os.getenv("ADMIN_PASSWORD", "admin123")

    # Model paths
    @property
    def model_config_path(self) -> Path:
        return self.WEIGHTS_DIR / "model_config.json"

    @property
    def model_weights_path(self) -> Path:
        return self.WEIGHTS_DIR / "golpo_gpt_weights.pt"

    @property
    def token_merges_path(self) -> Path:
        return self.WEIGHTS_DIR / "merged_rules.json"

    @property
    def model_vocab_path(self) -> Path:
        return self.WEIGHTS_DIR / "vocab.json"


# Single shared instance imported across the backend
settings = Settings()
