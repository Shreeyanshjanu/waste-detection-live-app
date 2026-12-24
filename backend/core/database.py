"""SQLAlchemy models and session handling (Supabase Postgres in production, SQLite locally)."""
from datetime import datetime, timezone

from sqlalchemy import (
    JSON, Boolean, Column, DateTime, Float, ForeignKey, Integer, String, create_engine,
)
from sqlalchemy.dialects.postgresql import ARRAY, DOUBLE_PRECISION
from sqlalchemy.orm import declarative_base, relationship, sessionmaker

from core.config import get_settings

settings = get_settings()

_engine_kwargs = {"pool_pre_ping": True}
if settings.database_url.startswith("sqlite"):
    _engine_kwargs["connect_args"] = {"check_same_thread": False}
else:
    _engine_kwargs.update(pool_size=5, max_overflow=5, pool_recycle=300)

engine = create_engine(settings.database_url, **_engine_kwargs)
SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
Base = declarative_base()

# float8[] on Postgres, JSON list on SQLite
EmbeddingType = JSON().with_variant(ARRAY(DOUBLE_PRECISION), "postgresql")


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    first_name = Column(String(80), nullable=False)
    last_name = Column(String(80), nullable=False)
    phone = Column(String(20), unique=True, nullable=False, index=True)
    email = Column(String(255), nullable=True)
    total_points = Column(Integer, nullable=False, default=0)
    is_verified = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)

    face = relationship("FaceEmbedding", uselist=False, back_populates="user",
                        cascade="all, delete-orphan")
    logs = relationship("WasteLog", back_populates="user", cascade="all, delete-orphan")

    @property
    def full_name(self) -> str:
        return f"{self.first_name} {self.last_name}"


class FaceEmbedding(Base):
    """Biometric data kept in its own table; never returned by the API."""
    __tablename__ = "face_embeddings"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"),
                     unique=True, nullable=False)
    embedding = Column(EmbeddingType, nullable=False)  # 128 floats
    model = Column(String(40), nullable=False, default="dlib_resnet_v1")
    created_at = Column(DateTime(timezone=True), nullable=False, default=_now)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=_now, onupdate=_now)
    user = relationship("User", back_populates="face")


class WasteLog(Base):
    __tablename__ = "waste_logs"
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"),
                     nullable=False, index=True)
    waste_type = Column(String(40), nullable=False)
    confidence = Column(Float, nullable=False)
    points_earned = Column(Integer, nullable=False)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=_now, index=True)
    user = relationship("User", back_populates="logs")


def init_db() -> None:
    """Create tables locally. On Supabase the SQL migration is the source of truth."""
    if settings.database_url.startswith("sqlite"):
        Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
