from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from database import get_db, User
from datetime import datetime, timedelta
from jose import jwt
from passlib.context import CryptContext

router = APIRouter(prefix="/auth", tags=["Authentication"])

# Secret key for JWT — in real production use environment variable
SECRET_KEY = "your-secret-key-keep-it-safe"
ALGORITHM = "HS256"
TOKEN_EXPIRE_HOURS = 24

# Password hashing setup
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ─── Input Models ─────────────────────────────────────────
class UserInput(BaseModel):
    username: str
    password: str

# ─── Helper Functions ─────────────────────────────────────
def hash_password(password: str) -> str:
    return pwd_context.hash(password)

def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)

def create_token(username: str) -> str:
    expire = datetime.utcnow() + timedelta(hours=TOKEN_EXPIRE_HOURS)
    data = {"sub": username, "exp": expire}
    return jwt.encode(data, SECRET_KEY, algorithm=ALGORITHM)

# ─── ENDPOINT 1: Register ─────────────────────────────────
@router.post("/register")
def register(user_input: UserInput, db: Session = Depends(get_db)):
    # Check if username already exists
    existing = db.query(User).filter(User.username == user_input.username).first()
    if existing:
        raise HTTPException(status_code=400, detail="Username already exists")

    # Create new user with hashed password
    new_user = User(
        username=user_input.username,
        password=hash_password(user_input.password),
        total_points=0
    )
    db.add(new_user)
    db.commit()

    return {"message": f"User {user_input.username} registered successfully ✅"}

# ─── ENDPOINT 2: Login ────────────────────────────────────
@router.post("/login")
def login(user_input: UserInput, db: Session = Depends(get_db)):
    # Find user in database
    user = db.query(User).filter(User.username == user_input.username).first()

    # Check user exists and password is correct
    if not user or not verify_password(user_input.password, user.password):
        raise HTTPException(status_code=401, detail="Wrong username or password")

    # Create and return token
    token = create_token(user.username)
    return {
        "access_token": token,
        "token_type": "bearer",
        "username": user.username
    }