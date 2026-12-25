"""Profile, points and history for the logged-in user."""
import logging

from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from core.database import User, WasteLog, get_db
from core.security import get_current_user
from schemas import HistoryOut, LogOut, PointsOut, UserOut, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])
log = logging.getLogger(__name__)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user


@router.patch("/me", response_model=UserOut)
def update_me(body: UserUpdate, user: User = Depends(get_current_user),
              db: Session = Depends(get_db)):
    for k, v in body.model_dump(exclude_unset=True).items():
        setattr(user, k, v)
    db.commit()
    db.refresh(user)
    return user


@router.delete("/me", status_code=204)
def delete_me(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """Delete the account, its face embedding and its history."""
    db.delete(user)
    db.commit()
    log.info("Deleted user id=%s", user.id)
    return Response(status_code=204)


@router.get("/points", response_model=PointsOut)
def points(user: User = Depends(get_current_user)):
    return PointsOut(username=user.full_name, phone=user.phone, total_points=user.total_points)


@router.get("/history", response_model=HistoryOut)
def history(limit: int = Query(50, ge=1, le=500), user: User = Depends(get_current_user),
            db: Session = Depends(get_db)):
    total = db.scalar(select(func.count()).where(WasteLog.user_id == user.id))
    logs = db.scalars(select(WasteLog).where(WasteLog.user_id == user.id)
                      .order_by(WasteLog.timestamp.desc()).limit(limit)).all()
    return HistoryOut(total_points=user.total_points, total_scans=total,
                      history=[LogOut.model_validate(l) for l in logs])
