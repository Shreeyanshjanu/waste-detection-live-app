from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from sqlalchemy.orm import Session
from database import get_db, User
from routers.auth import create_token
import face_recognition
import numpy as np
import json
import io
from PIL import Image as PILImage, ImageOps
from pydantic import BaseModel
from typing import Optional

router = APIRouter(prefix="/face", tags=["Face Authentication"])

# ─── Helper: image bytes to face encoding ─────────────────
def get_face_encoding(image_bytes: bytes):
    pil_image = PILImage.open(io.BytesIO(image_bytes))
    pil_image = ImageOps.exif_transpose(pil_image)
    pil_image = pil_image.convert('RGB')

    max_width = 1200
    if pil_image.width > max_width:
        ratio = max_width / pil_image.width
        new_height = int(pil_image.height * ratio)
        pil_image = pil_image.resize(
            (max_width, new_height),
            PILImage.LANCZOS
        )

    image_array = np.array(pil_image)
    face_locations = face_recognition.face_locations(
        image_array,
        model="hog",
        number_of_times_to_upsample=2
    )

    if len(face_locations) == 0:
        return None

    encodings = face_recognition.face_encodings(image_array, face_locations)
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
            token = create_token(user.phone)
            return {
                "access_token": token,
                "token_type"  : "bearer",
                "username"    : f"{user.first_name} {user.last_name}",
                "phone"       : user.phone,
                "confidence"  : f"{(1 - distance) * 100:.2f}%"
            }

    raise HTTPException(
        status_code=404,
        detail="Face not recognized. Please register."
    )

# ─── ENDPOINT 2: Register With Face ───────────────────────
class RegisterInput(BaseModel):
    first_name: str
    last_name:  str
    phone:      str
    email:      Optional[str] = None

@router.post("/register-face")
async def register_face(
    first_name: str,
    last_name:  str,
    phone:      str,
    email:      Optional[str] = None,
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    # Check phone already registered
    existing = db.query(User).filter(
        User.phone == phone
    ).first()
    if existing:
        raise HTTPException(
            status_code=400,
            detail="Phone number already registered"
        )

    image_bytes = await file.read()
    encoding = get_face_encoding(image_bytes)

    if encoding is None:
        raise HTTPException(
            status_code=400,
            detail="No face detected. Please try again."
        )

    new_user = User(
        first_name    = first_name,
        last_name     = last_name,
        phone         = phone,
        email         = email,
        total_points  = 0,
        face_encoding = json.dumps(encoding.tolist())
    )
    db.add(new_user)
    db.commit()

    token = create_token(phone)
    return {
        "access_token": token,
        "token_type"  : "bearer",
        "username"    : f"{first_name} {last_name}",
        "phone"       : phone,
        "message"     : "Registered successfully ✅"
    }