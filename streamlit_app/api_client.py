"""Thin HTTP client for the FastAPI backend. The frontend never talks to the database."""
from dataclasses import dataclass
from typing import Any

import requests


@dataclass
class ApiResult:
    ok: bool
    status: int
    data: Any = None
    error: str | None = None


class ApiClient:
    def __init__(self, base_url: str, timeout: int = 90):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def _call(self, method: str, path: str, token: str | None = None, **kw) -> ApiResult:
        headers = {"Authorization": f"Bearer {token}"} if token else {}
        try:
            r = requests.request(method, f"{self.base_url}{path}", headers=headers,
                                 timeout=self.timeout, **kw)
        except requests.ConnectionError:
            return ApiResult(False, 0, error="Cannot reach the server. It may be waking up, retry in a moment.")
        except requests.Timeout:
            return ApiResult(False, 0, error="The server took too long to respond. Please retry.")
        if r.status_code == 204:
            return ApiResult(True, 204)
        try:
            body = r.json()
        except ValueError:
            body = None
        if r.ok:
            return ApiResult(True, r.status_code, body)
        detail = body.get("detail") if isinstance(body, dict) else None
        if isinstance(detail, list):  # pydantic validation errors
            detail = "; ".join(d.get("msg", "") for d in detail)
        return ApiResult(False, r.status_code, body, detail or f"Request failed ({r.status_code})")

    @staticmethod
    def _file(image: bytes):
        return {"file": ("image.jpg", image, "image/jpeg")}

    def health(self) -> ApiResult:
        return self._call("GET", "/health")

    def face_login(self, image: bytes) -> ApiResult:
        return self._call("POST", "/face/login", files=self._file(image))

    def register(self, first: str, last: str, phone: str, email: str | None, image: bytes) -> ApiResult:
        data = {"first_name": first, "last_name": last, "phone": phone}
        if email:
            data["email"] = email
        return self._call("POST", "/face/register", data=data, files=self._file(image))

    def detect(self, token: str, image: bytes) -> ApiResult:
        return self._call("POST", "/detect", token, files=self._file(image))

    def me(self, token: str) -> ApiResult:
        return self._call("GET", "/users/me", token)

    def update_me(self, token: str, **fields) -> ApiResult:
        return self._call("PATCH", "/users/me", token, json=fields)

    def update_face(self, token: str, image: bytes) -> ApiResult:
        return self._call("PUT", "/face/me", token, files=self._file(image))

    def delete_me(self, token: str) -> ApiResult:
        return self._call("DELETE", "/users/me", token)

    def history(self, token: str, limit: int = 100) -> ApiResult:
        return self._call("GET", "/users/history", token, params={"limit": limit})
