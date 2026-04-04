from fastapi import APIRouter, HTTPException, UploadFile, File
from sqlalchemy.orm import Session
from fastapi import Depends
from database import get_db, User
from routers.auth import create_token
import face_recognition
import numpy as np
import json
import io
from pydantic import BaseModel

router = APIRouter(prefix="/face", tags=["Face Authentication"])

# ─── Helper: image bytes to face encoding ─────────────────
def get_face_encoding(image_bytes: bytes):
    image = face_recognition.load_image_file(
        io.BytesIO(image_bytes)
    )
    encodings = face_recognition.face_encodings(image)
    if len(encodings) == 0:
        return None
    return encodings[0]

# ─── ENDPOINT 1: Face Login ───────────────────────────────
@router.post("/face-login")
async def face_login(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    image_bytes = await file.read()
    unknown_encoding = get_face_encoding(image_bytes)

    if unknown_encoding is None:
        raise HTTPException(
            status_code=400,
            detail="No face detected. Please try again."
        )

    users = db.query(User).filter(
        User.face_encoding != None
    ).all()

    for user in users:
        known_encoding = np.array(json.loads(user.face_encoding))
        distance = face_recognition.face_distance(
            [known_encoding], unknown_encoding
        )[0]

        if distance < 0.5:
            token = create_token(user.username)
            return {
                "access_token": token,
                "token_type"  : "bearer",
                "username"    : user.username,
                "confidence"  : f"{(1 - distance) * 100:.2f}%"
            }

    # No match → new user
    raise HTTPException(
        status_code=404,
        detail="Face not recognized. Please register."
    )

# ─── ENDPOINT 2: Register With Face Only ──────────────────
class RegisterInput(BaseModel):
    username: str

@router.post("/register-face")
async def register_face(
    username: str,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # Check username taken
    existing = db.query(User).filter(
        User.username == username
    ).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Username already taken"
        )

    image_bytes = await file.read()
    encoding = get_face_encoding(image_bytes)

    if encoding is None:
        raise HTTPException(
            status_code=400,
            detail="No face detected. Please try again."
        )

    # Create user with face encoding
    new_user = User(
        username=username,
        total_points=0,
        face_encoding=json.dumps(encoding.tolist())
    )
    db.add(new_user)
    db.commit()

    # Return token immediately after registration
    token = create_token(username)
    return {
        "access_token": token,
        "token_type"  : "bearer",
        "username"    : username,
        "message"     : "Registered successfully ✅"
    }