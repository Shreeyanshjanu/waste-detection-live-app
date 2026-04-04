from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

DATABASE_URL = "sqlite:///./waste.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

Base = declarative_base()
SessionLocal = sessionmaker(bind=engine)

# ─── TABLE 1: Users ───────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True)
    first_name    = Column(String, nullable=False)
    last_name     = Column(String, nullable=False)
    phone         = Column(String, unique=True, nullable=False)
    email         = Column(String, nullable=True)
    face_encoding = Column(Text, nullable=True)
    total_points  = Column(Integer, default=0)
    is_verified   = Column(Boolean, default=True)
    created_at    = Column(DateTime, default=datetime.utcnow)

# ─── TABLE 2: Waste Logs ──────────────────────────────────
class WasteLog(Base):
    __tablename__ = "waste_logs"

    id            = Column(Integer, primary_key=True)
    user_id       = Column(Integer)
    waste_type    = Column(String)
    confidence    = Column(Float)
    points_earned = Column(Integer)
    timestamp     = Column(DateTime, default=datetime.utcnow)

Base.metadata.create_all(bind=engine)

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()