"""Central configuration loaded from environment variables (and optional .env)."""
import json
import os
from functools import lru_cache
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

try:  # optional local .env support
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except ImportError:  # pragma: no cover
    pass


class Settings:
    def __init__(self) -> None:
        url = os.environ.get("DATABASE_URL", f"sqlite:///{BASE_DIR / 'dev.db'}")
        if url.startswith("postgres://"):
            url = url.replace("postgres://", "postgresql://", 1)
        if url.startswith("postgresql://"):  # SQLAlchemy 2.1 defaults to psycopg3; we ship psycopg2
            url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
        self.database_url: str = url

        self.jwt_secret: str = os.environ.get("JWT_SECRET", "")
        if not self.jwt_secret:
            if os.environ.get("ENV", "development") == "production":
                raise RuntimeError("JWT_SECRET must be set in production")
            self.jwt_secret = "dev-only-insecure-secret"
        self.jwt_algorithm = "HS256"
        self.token_expire_minutes = int(os.environ.get("TOKEN_EXPIRE_MINUTES", "60"))

        self.model_path = Path(os.environ.get("MODEL_PATH", BASE_DIR / "models" / "best.onnx"))
        self.model_file_id = os.environ.get("MODEL_FILE_ID", "")
        self.face_match_threshold = float(os.environ.get("FACE_MATCH_THRESHOLD", "0.5"))
        self.max_upload_mb = int(os.environ.get("MAX_UPLOAD_MB", "8"))
        self.cors_origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "*").split(",") if o.strip()]

        with open(BASE_DIR / "config.json", encoding="utf-8") as f:
            cfg = json.load(f)
        self.waste_points: dict[str, int] = cfg["waste_points"]
        self.default_points: int = cfg["default_points"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
