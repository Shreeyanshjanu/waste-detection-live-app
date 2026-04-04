from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, Text
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime

# This creates/connects to a local SQLite database file
DATABASE_URL = "sqlite:///./waste.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})

# Each database table will inherit from this Base class
Base = declarative_base()

# Session is how we talk to the database
SessionLocal = sessionmaker(bind=engine)

# ─── TABLE 1: Users ───────────────────────────────────────
class User(Base):
    __tablename__ = "users"

    id            = Column(Integer, primary_key=True)
    username      = Column(String, unique=True)
    total_points  = Column(Integer, default=0)
    created_at    = Column(DateTime, default=datetime.utcnow)
    face_encoding = Column(Text, nullable=True)

# ─── TABLE 2: Waste Logs ──────────────────────────────────
class WasteLog(Base):
    __tablename__ = "waste_logs"

    id            = Column(Integer, primary_key=True)
    user_id       = Column(Integer)
    waste_type    = Column(String)
    confidence    = Column(Float)
    points_earned = Column(Integer)
    timestamp     = Column(DateTime, default=datetime.utcnow)

# Create all tables in the database
Base.metadata.create_all(bind=engine)

# Dependency — used in every endpoint to get DB connection
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


