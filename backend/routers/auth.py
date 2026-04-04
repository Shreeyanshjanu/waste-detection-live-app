from fastapi import APIRouter
from datetime import datetime, timedelta
from jose import jwt

router = APIRouter(prefix="/auth", tags=["Authentication"])

SECRET_KEY = "your-secret-key-keep-it-safe"
ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 168  # 7 days

def create_token(identifier: str) -> str:
    expire = datetime.utcnow() + timedelta(hours=TOKEN_EXPIRE_HOURS)
    data = {"sub": identifier, "exp": expire}
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)