"""Pydantic request/response models."""
import re
from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, field_validator

PHONE_RE = re.compile(r"^\+?[0-9]{7,15}$")
NAME_RE = re.compile(r"^[A-Za-z][A-Za-z .'-]{0,79}$")


def clean_phone(v: str) -> str:
    v = re.sub(r"[\s-]", "", v or "")
    if not PHONE_RE.match(v):
        raise ValueError("Phone must be 7-15 digits, optionally starting with +")
    return v


def clean_name(v: str) -> str:
    v = (v or "").strip()
    if not NAME_RE.match(v):
        raise ValueError("Name must contain only letters, spaces, . ' -")
    return v


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    first_name: str
    last_name: str
    phone: str
    email: str | None
    total_points: int
    created_at: datetime


class AuthOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut
    confidence: float | None = None
    message: str


class UserUpdate(BaseModel):
    first_name: str | None = None
    last_name: str | None = None
    email: EmailStr | None = None

    @field_validator("first_name", "last_name")
    @classmethod
    def _name(cls, v):
        return None if v is None else clean_name(v)


class DetectionOut(BaseModel):
    waste_type: str
    confidence: float
    points_earned: int
    total_points: int


class LogOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    waste_type: str
    confidence: float
    points_earned: int
    timestamp: datetime


class HistoryOut(BaseModel):
    total_points: int
    total_scans: int
    history: list[LogOut]


class PointsOut(BaseModel):
    username: str
    phone: str
    total_points: int
