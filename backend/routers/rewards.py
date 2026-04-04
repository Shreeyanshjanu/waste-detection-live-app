from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from database import get_db, User, WasteLog
from routers.detect import get_current_user

router = APIRouter(prefix="/users", tags=["Rewards"])

# ─── ENDPOINT 1: Get Total Points ─────────────────────────
@router.get("/points")
def get_points(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return {
        "username"    : f"{current_user.first_name} {current_user.last_name}",
        "phone"       : current_user.phone,
        "total_points": current_user.total_points
    }

@router.get("/history")
def get_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    logs = db.query(WasteLog)\
             .filter(WasteLog.user_id == current_user.id)\
             .order_by(WasteLog.timestamp.desc())\
             .all()

    history = [
        {
            "waste_type"   : log.waste_type,
            "confidence"   : f"{log.confidence:.2%}",
            "points_earned": log.points_earned,
            "timestamp"    : log.timestamp
        }
        for log in logs
    ]

    return {
        "username"    : f"{current_user.first_name} {current_user.last_name}",
        "total_points": current_user.total_points,
        "total_scans" : len(history),
        "history"     : history
    }