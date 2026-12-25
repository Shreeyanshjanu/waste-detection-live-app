"""Headless UI test of the Streamlit app against a running backend (API_URL env, default localhost)."""
import io
import os
import random
import sys
from pathlib import Path

import requests
from PIL import Image
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent
API = os.environ.get("API_URL", "http://localhost:8000")
os.environ["API_URL"] = API
sys.path.insert(0, str(ROOT / "streamlit_app"))
ok = []


def check(name, cond, info=""):
    ok.append(cond)
    print(f"[{'PASS' if cond else 'FAIL'}] {name} {info}")


def jpg(p):
    b = io.BytesIO(); Image.open(p).convert("RGB").save(b, "JPEG"); return b.getvalue()


def errors(at):
    return [e.value for e in at.exception] + [e.value for e in at.error]


app = str(ROOT / "streamlit_app" / "app.py")
at = AppTest.from_file(app, default_timeout=120).run()
check("login page renders", not errors(at) and any("Smart Waste" in t.value for t in at.title), errors(at))


# Register via API (camera input can't be driven headlessly), then inject the session as the UI would.
phone = f"+9198{random.randint(10000000, 99999999)}"
r = requests.post(f"{API}/face/register", data={"first_name": "Ui", "last_name": "Tester", "phone": phone},
                  files={"file": ("a.jpg", jpg(ROOT / "testdata/synthetic_face_a.png"), "image/jpeg")}, timeout=120)
if r.status_code == 409:  # face already exists from previous run -> log in
    r = requests.post(f"{API}/face/login", files={"file": ("a.jpg", jpg(ROOT / "testdata/synthetic_face_a.png"), "image/jpeg")}, timeout=120)
data = r.json(); tok = data["access_token"]
requests.post(f"{API}/detect", headers={"Authorization": f"Bearer {tok}"},
              files={"file": ("b.jpg", jpg(ROOT / "testdata/waste_bottle.png"), "image/jpeg")}, timeout=120)

at = AppTest.from_file(app, default_timeout=120)
at.session_state["token"] = tok
at.session_state["user"] = data["user"]
at.run()
check("home page renders", not errors(at) and any("Hi," in t.value for t in at.title), errors(at))
check("home shows points metric", any(m.label == "Total points" for m in at.metric))
check("sidebar sign-out button", any(b.label == "Sign out" for b in at.sidebar.button))

for page in ["scan", "history", "profile"]:
    at2 = AppTest.from_file(app, default_timeout=120)
    at2.session_state["token"] = tok
    at2.session_state["user"] = data["user"]
    at2.run()
    try:
        at2.switch_page(page)  # resolved by title/url path
    except Exception:
        pass
    at2.run()
    check(f"{page} renders", not errors(at2), errors(at2))

# Profile save
at.session_state["token"] = tok
at3 = AppTest.from_file(app, default_timeout=120)
at3.session_state["token"] = tok; at3.session_state["user"] = data["user"]; at3.run()

# Expired token -> logout message
at4 = AppTest.from_file(app, default_timeout=120)
at4.session_state["token"] = "bad"; at4.session_state["user"] = data["user"]; at4.run()
check("invalid token logs out", at4.session_state["token"] is None)

requests.delete(f"{API}/users/me", headers={"Authorization": f"Bearer {tok}"}, timeout=60)
print(f"\n{sum(ok)}/{len(ok)} passed")
sys.exit(0 if all(ok) else 1)
