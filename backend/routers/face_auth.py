"""Face registration, face login and face re-enrolment."""
import logging

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from core.config import get_settings
from core.database import FaceEmbedding, User, get_db
from core.images import read_image
from core.security import create_token, get_current_user
from schemas import AuthOut, UserOut, clean_name, clean_phone
from services.face import FaceError, best_match, extract_embedding

router = APIRouter(prefix="/face", tags=["Face Authentication"])
log = logging.getLogger(__name__)


async def _embedding_from_upload(file: UploadFile) -> list[float]:
    img = await read_image(file)
    try:
        return await run_in_threadpool(extract_embedding, img)
    except FaceError as e:
        raise HTTPException(422, str(e))


def _find_match(db: Session, embedding: list[float], exclude_user: int | None = None):
    rows = db.execute(select(FaceEmbedding.user_id, FaceEmbedding.embedding)).all()
    cands = [(uid, emb) for uid, emb in rows if uid != exclude_user]
    return best_match(embedding, cands, get_settings().face_match_threshold)


@router.post("/register", response_model=AuthOut, status_code=201)
async def register_face(
    first_name: str = Form(...),
    last_name: str = Form(...),
    phone: str = Form(...),
    email: str | None = Form(None),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    try:
        first_name, last_name, phone = clean_name(first_name), clean_name(last_name), clean_phone(phone)
    except ValueError as e:
        raise HTTPException(422, str(e))
    email = (email or "").strip() or None

    if db.scalar(select(User.id).where(User.phone == phone)):
        raise HTTPException(409, "Phone number already registered")

    embedding = await _embedding_from_upload(file)
    if _find_match(db, embedding):
        raise HTTPException(409, "This face is already registered. Please log in instead.")

    user = User(first_name=first_name, last_name=last_name, phone=phone, email=email)
    user.face = FaceEmbedding(embedding=embedding)
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Phone number already registered")
    db.refresh(user)
    log.info("Registered user id=%s", user.id)
    return AuthOut(access_token=create_token(user.id), user=UserOut.model_validate(user),
                   message="Registered successfully")


@router.post("/login", response_model=AuthOut)
async def face_login(file: UploadFile = File(...), db: Session = Depends(get_db)):
    embedding = await _embedding_from_upload(file)
    match = _find_match(db, embedding)
    if match is None:
        log.info("Face login: no match")
        raise HTTPException(404, "Face not recognized. Please register.")
    user_id, distance = match
    user = db.get(User, user_id)
    log.info("Face login success user id=%s distance=%.3f", user_id, distance)
    return AuthOut(access_token=create_token(user.id), user=UserOut.model_validate(user),
                   confidence=round((1 - distance) * 100, 2), message="Welcome back")


@router.put("/me", response_model=UserOut)
async def update_face(file: UploadFile = File(...), user: User = Depends(get_current_user),
                      db: Session = Depends(get_db)):
    """Re-enrol the logged-in user's face."""
    embedding = await _embedding_from_upload(file)
    other = _find_match(db, embedding, exclude_user=user.id)
    if other:
        raise HTTPException(409, "This face belongs to another registered user.")
    if user.face:
        user.face.embedding = embedding
    else:
        user.face = FaceEmbedding(embedding=embedding)
    db.commit()
    log.info("Face updated for user id=%s", user.id)
    return user
