"""End-to-end API smoke test using SYNTHETIC (AI-generated) faces only.

Usage: python tests/smoke_test.py http://localhost:8000 testdata
Registers a throwaway user, exercises every endpoint, then deletes the user.
"""
import io
import random
import sys
from pathlib import Path

import requests
from PIL import Image

BASE = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://localhost:8000"
DATA = Path(sys.argv[2] if len(sys.argv) > 2 else "testdata")
T = 180
results = []


def check(name, cond, info=""):
    results.append(cond)
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {info}")


def jpg(path, crop=0):
    img = Image.open(path).convert("RGB")
    if crop:  # slightly different photo of same person
        w, h = img.size
        img = img.crop((crop, crop, w - crop, h - crop))
    b = io.BytesIO()
    img.save(b, "JPEG", quality=90)
    return b.getvalue()


def f(b):
    return {"file": ("x.jpg", b, "image/jpeg")}


face_a, face_a2 = jpg(DATA / "synthetic_face_a.png"), jpg(DATA / "synthetic_face_a.png", crop=30)
face_b, bottle = jpg(DATA / "synthetic_face_b.png"), jpg(DATA / "waste_bottle.png")
phone = f"+9199{random.randint(10000000, 99999999)}"

r = requests.get(f"{BASE}/health", timeout=T); check("health", r.status_code == 200, r.text)
r = requests.get(f"{BASE}/docs", timeout=T); check("docs", r.status_code == 200)
r = requests.post(f"{BASE}/face/login", files=f(bottle), timeout=T)
check("login no face -> 422", r.status_code == 422, r.text)
r = requests.post(f"{BASE}/face/login", files={"file": ("x.txt", b"hello", "text/plain")}, timeout=T)
check("non-image -> 415", r.status_code == 415)
r = requests.post(f"{BASE}/face/register", data={"first_name": "Test", "last_name": "User", "phone": "abc"},
                  files=f(face_a), timeout=T)
check("invalid phone -> 422", r.status_code == 422, r.text)

r = requests.post(f"{BASE}/face/register", data={"first_name": "Synthetic", "last_name": "Alpha",
                  "phone": phone}, files=f(face_a), timeout=T)
check("register", r.status_code == 201, r.status_code)
assert "embedding" not in r.text and "face" not in r.json()["user"]
r = requests.post(f"{BASE}/face/register", data={"first_name": "Dup", "last_name": "Phone",
                  "phone": phone}, files=f(face_b), timeout=T)
check("duplicate phone -> 409", r.status_code == 409)

r = requests.post(f"{BASE}/face/login", files=f(face_a2), timeout=T)
check("face login same person", r.status_code == 200 and r.json()["user"]["phone"] == phone,
      str(r.json().get("confidence")))
tok = r.json()["access_token"]; H = {"Authorization": f"Bearer {tok}"}
r = requests.post(f"{BASE}/face/login", files=f(face_b), timeout=T)
check("unknown face -> 404", r.status_code == 404)

r = requests.get(f"{BASE}/users/me", timeout=T); check("no token -> 401", r.status_code == 401)
r = requests.get(f"{BASE}/users/me", headers={"Authorization": "Bearer junk"}, timeout=T)
check("bad token -> 401", r.status_code == 401)
r = requests.post(f"{BASE}/detect", files=f(bottle), headers=H, timeout=T)
check("detect", r.status_code == 200, r.text)
r = requests.post(f"{BASE}/detect", files=f(bottle), headers=H, timeout=T)
r = requests.get(f"{BASE}/users/history", headers=H, timeout=T)
check("history 2 scans", r.status_code == 200 and r.json()["total_scans"] == 2, f"points={r.json()['total_points']}")
r = requests.get(f"{BASE}/users/points", headers=H, timeout=T); check("points", r.status_code == 200)
r = requests.patch(f"{BASE}/users/me", json={"email": "alpha@example.com"}, headers=H, timeout=T)
check("update profile", r.status_code == 200 and r.json()["email"] == "alpha@example.com")
r = requests.patch(f"{BASE}/users/me", json={"email": "bad"}, headers=H, timeout=T)
check("bad email -> 422", r.status_code == 422)
r = requests.put(f"{BASE}/face/me", files=f(face_a2), headers=H, timeout=T)
check("re-enrol face", r.status_code == 200)
r = requests.delete(f"{BASE}/users/me", headers=H, timeout=T); check("delete account", r.status_code == 204)
r = requests.post(f"{BASE}/face/login", files=f(face_a), timeout=T)
check("deleted face no longer matches", r.status_code == 404)
r = requests.get(f"{BASE}/users/me", headers=H, timeout=T); check("token of deleted user -> 401", r.status_code == 401)

print(f"\n{sum(results)}/{len(results)} passed")
sys.exit(0 if all(results) else 1)
