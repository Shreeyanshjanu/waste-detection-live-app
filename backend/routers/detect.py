"""Waste classification endpoint."""
import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.concurrency import run_in_threadpool
from sqlalchemy import update
from sqlalchemy.orm import Session

from core.database import User, WasteLog, get_db
from core.images import read_image
from core.security import get_current_user
from schemas import DetectionOut
from services.detector import classify, points_for

router = APIRouter(prefix="/detect", tags=["Detection"])
log = logging.getLogger(__name__)


@router.post("", response_model=DetectionOut)
@router.post("/", response_model=DetectionOut, include_in_schema=False)
async def detect_waste(file: UploadFile = File(...), user: User = Depends(get_current_user),
                       db: Session = Depends(get_db)):
    img = await read_image(file, max_width=640)
    try:
        waste_type, confidence = await run_in_threadpool(classify, img)
    except RuntimeError as e:
        log.error("Model unavailable: %s", e)
        raise HTTPException(503, "Detection model is unavailable")
    points = points_for(waste_type)

    db.add(WasteLog(user_id=user.id, waste_type=waste_type, confidence=confidence,
                    points_earned=points))
    # atomic increment avoids lost updates under concurrency
    db.execute(update(User).where(User.id == user.id)
               .values(total_points=User.total_points + points))
    db.commit()
    db.refresh(user)
    log.info("Detection user=%s type=%s conf=%.3f", user.id, waste_type, confidence)
    return DetectionOut(waste_type=waste_type, confidence=round(confidence, 4),
                        points_earned=points, total_points=user.total_points)
