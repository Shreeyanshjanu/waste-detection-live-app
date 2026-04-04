from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from database import get_db, User, WasteLog
from ultralytics import YOLO
from PIL import Image
from jose import jwt, JWTError
from fastapi.security import OAuth2PasswordBearer
import json
import io

router = APIRouter(prefix="/detect", tags=["Detection"])

# Load config
with open("config.json") as f:
    config = json.load(f)

# Load YOLO model once when server starts
model = YOLO(config["model_path"])

# JWT settings — must match auth.py
SECRET_KEY = "your-secret-key-keep-it-safe"
ALGORITHM  = "HS256"

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

# ─── Helper: Get current user from token ──────────────────
def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    try:
        payload  = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        identifier = payload.get("sub")
        if identifier is None:
            raise HTTPException(status_code=401, detail="Invalid token")
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")

    # Try finding by phone
    user = db.query(User).filter(
        User.phone == identifier
    ).first()
    if user is None:
        raise HTTPException(status_code=401, detail="User not found")
    return user

# ─── Helper: Calculate points ─────────────────────────────
def get_points(waste_type: str) -> int:
    return config["waste_points"].get(
        waste_type,
        config["default_points"]
    )

# ─── ENDPOINT: Detect Waste ───────────────────────────────
@router.post("/")
async def detect_waste(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    # 1. Read image from request
    image_bytes = await file.read()
    image = Image.open(io.BytesIO(image_bytes))

    # 2. Run YOLO prediction
    results    = model.predict(image, verbose=False)
    probs      = results[0].probs
    waste_type = model.names[probs.top1]
    confidence = probs.top1conf.item()

    # 3. Calculate points
    points = get_points(waste_type)

    # 4. Save waste log to database
    log = WasteLog(
        user_id      = current_user.id,
        waste_type   = waste_type,
        confidence   = confidence,
        points_earned= points
    )
    db.add(log)

    # 5. Update user total points
    current_user.total_points += points
    db.commit()

    # 6. Return result
    return {
        "waste_type"   : waste_type,
        "confidence"   : f"{confidence:.2%}",
        "points_earned": points,
        "total_points" : current_user.total_points
    }