"""Smart Waste Detection - Streamlit web frontend (replaces the Flutter app)."""
import os
import time

import pandas as pd
import streamlit as st

from api_client import ApiClient

st.set_page_config(page_title="Smart Waste", page_icon="♻️", layout="centered")


def _setting(key: str, default: str) -> str:
    try:
        return str(st.secrets[key])
    except (KeyError, FileNotFoundError, Exception):  # no secrets file locally
        return os.environ.get(key, default)


API_URL = _setting("API_URL", "http://localhost:8000")
INACTIVITY_SECONDS = int(_setting("INACTIVITY_SECONDS", "120"))
api = ApiClient(API_URL)

WASTE_ICONS = {"plastic": "🧴", "metal": "🥫", "glass": "🍾", "paper": "📄", "cardboard": "📦"}

st.markdown("""
<style>
  .block-container {max-width: 820px; padding-top: 2rem;}
  div[data-testid="stMetric"] {background: rgba(46,160,67,.08); border-radius: 12px; padding: 12px 16px;}
  .result-card {border-radius: 14px; padding: 18px; background: rgba(46,160,67,.10); text-align:center;}
  .result-card h2 {margin: 0;}
</style>
""", unsafe_allow_html=True)

# ─── Session state ──────────────────────────────────────────────
ss = st.session_state
ss.setdefault("token", None)
ss.setdefault("user", None)
ss.setdefault("last_active", time.time())
ss.setdefault("flash", None)


def login(data: dict) -> None:
    ss.token, ss.user, ss.last_active = data["access_token"], data["user"], time.time()


def logout(message: str | None = None) -> None:
    for k in ("token", "user", "last_result"):
        ss.pop(k, None)
    ss.token = ss.user = None
    ss.flash = message
    st.rerun()


def handle_auth_error(res) -> None:
    if res.status == 401:
        logout("Your session expired. Please log in again.")
    st.error(res.error)


# Inactivity auto-logout (Flutter app used a kiosk-style timer)
if ss.token and time.time() - ss.last_active > INACTIVITY_SECONDS:
    logout("Logged out after inactivity.")
ss.last_active = time.time()

if ss.flash:
    st.info(ss.flash)
    ss.flash = None


def image_input(label: str, key: str) -> bytes | None:
    mode = st.radio("Image source", ["Camera", "Upload"], horizontal=True, key=f"{key}_mode",
                    label_visibility="collapsed")
    if mode == "Camera":
        f = st.camera_input(label, key=f"{key}_cam")
    else:
        f = st.file_uploader(label, type=["jpg", "jpeg", "png", "webp"], key=f"{key}_up")
    return f.getvalue() if f else None


# ─── Public pages ───────────────────────────────────────────────
def page_login():
    st.title("♻️ Smart Waste")
    st.caption("Look at the camera to sign in with your face.")
    img = image_input("Take a photo of your face", "login")
    if img and st.button("Sign in", type="primary", use_container_width=True):
        with st.spinner("Recognising face..."):
            res = api.face_login(img)
        if res.ok:
            login(res.data)
            ss.flash = f"Welcome back, {res.data['user']['first_name']}. Match confidence {res.data['confidence']}%"
            st.rerun()
        elif res.status == 404:
            st.warning("Face not recognised. Create an account in the Register tab.")
        else:
            st.error(res.error)


def page_register():
    st.title("Create account")
    st.caption("Your face is converted to a numeric signature. The photo itself is not stored.")
    with st.form("register"):
        c1, c2 = st.columns(2)
        first = c1.text_input("First name *", max_chars=80)
        last = c2.text_input("Last name *", max_chars=80)
        phone = st.text_input("Phone *", placeholder="+919876543210", max_chars=16)
        email = st.text_input("Email (optional)")
        cam = st.camera_input("Selfie *")
        upl = st.file_uploader("...or upload a clear photo of your face", type=["jpg", "jpeg", "png", "webp"])
        img_file = cam or upl
        consent = st.checkbox("I consent to my facial signature being stored for sign-in.")
        submitted = st.form_submit_button("Register", type="primary", use_container_width=True)
    if submitted:
        if not (first and last and phone and img_file):
            st.error("Please fill all required fields and take a selfie.")
        elif not consent:
            st.error("Consent is required to register with face sign-in.")
        else:
            with st.spinner("Creating your account..."):
                res = api.register(first, last, phone, email or None, img_file.getvalue())
            if res.ok:
                login(res.data)
                ss.flash = "Account created. You're signed in."
                st.rerun()
            else:
                st.error(res.error)


# ─── Authenticated pages ────────────────────────────────────────
def page_home():
    u = ss.user
    st.title(f"Hi, {u['first_name']} 👋")
    res = api.history(ss.token, limit=5)
    if not res.ok:
        handle_auth_error(res)
        return
    d = res.data
    c1, c2 = st.columns(2)
    c1.metric("Total points", d["total_points"])
    c2.metric("Items recycled", d["total_scans"])
    st.subheader("Recent scans")
    if d["history"]:
        for h in d["history"]:
            st.write(f"{WASTE_ICONS.get(h['waste_type'], '🗑️')} **{h['waste_type'].title()}** "
                     f"· +{h['points_earned']} pts · {pd.to_datetime(h['timestamp']):%d %b %H:%M}")
    else:
        st.info("No scans yet. Head to **Scan waste** to earn your first points.")


def page_scan():
    st.title("Scan waste")
    st.caption("Point the camera at a single item: plastic, metal, glass, paper or cardboard.")
    img = image_input("Photo of the waste item", "scan")
    if img:
        st.image(img, width=320)
        if st.button("Detect & earn points", type="primary", use_container_width=True):
            with st.spinner("Classifying..."):
                res = api.detect(ss.token, img)
            if res.ok:
                ss.last_result = res.data
            else:
                handle_auth_error(res)
    r = ss.get("last_result")
    if r:
        st.markdown(
            f"<div class='result-card'><h2>{WASTE_ICONS.get(r['waste_type'], '🗑️')} {r['waste_type'].title()}</h2>"
            f"<p>Confidence {r['confidence']:.1%}</p><h3>+{r['points_earned']} points</h3>"
            f"<p>Total: {r['total_points']}</p></div>", unsafe_allow_html=True)


def page_history():
    st.title("History")
    with st.spinner("Loading..."):
        res = api.history(ss.token, limit=500)
    if not res.ok:
        handle_auth_error(res)
        return
    d = res.data
    c1, c2 = st.columns(2)
    c1.metric("Total points", d["total_points"])
    c2.metric("Total scans", d["total_scans"])
    if not d["history"]:
        st.info("No scans yet.")
        return
    df = pd.DataFrame(d["history"])
    df["timestamp"] = pd.to_datetime(df["timestamp"]).dt.strftime("%Y-%m-%d %H:%M")
    df["confidence"] = (df["confidence"] * 100).round(1)
    st.bar_chart(df.groupby("waste_type")["points_earned"].sum())
    st.dataframe(df[["timestamp", "waste_type", "confidence", "points_earned"]]
                 .rename(columns={"confidence": "confidence %", "points_earned": "points"}),
                 hide_index=True, use_container_width=True)


def page_profile():
    st.title("Profile")
    u = ss.user
    with st.form("profile"):
        c1, c2 = st.columns(2)
        first = c1.text_input("First name", u["first_name"])
        last = c2.text_input("Last name", u["last_name"])
        email = st.text_input("Email", u.get("email") or "")
        st.text_input("Phone", u["phone"], disabled=True)
        if st.form_submit_button("Save changes"):
            res = api.update_me(ss.token, first_name=first, last_name=last, email=email or None)
            if res.ok:
                ss.user = res.data
                st.success("Profile updated.")
            else:
                handle_auth_error(res)

    with st.expander("Update face signature"):
        f = st.camera_input("New selfie", key="reenrol")
        if f and st.button("Replace face signature"):
            with st.spinner("Updating..."):
                res = api.update_face(ss.token, f.getvalue())
            st.success("Face signature updated.") if res.ok else handle_auth_error(res)

    with st.expander("Delete account", icon="⚠️"):
        st.write("Permanently deletes your profile, face signature and scan history.")
        if st.checkbox("I understand this cannot be undone") and st.button("Delete my account", type="primary"):
            res = api.delete_me(ss.token)
            if res.ok:
                logout("Your account and biometric data were deleted.")
            else:
                handle_auth_error(res)


# ─── Navigation ─────────────────────────────────────────────────
if ss.token:
    with st.sidebar:
        st.markdown(f"**{ss.user['first_name']} {ss.user['last_name']}**")
        st.caption(f"Auto sign-out after {INACTIVITY_SECONDS}s of inactivity")
        if st.button("Sign out", use_container_width=True):
            logout("Signed out.")
    pages = [st.Page(page_home, title="Home", icon="🏠", default=True),
             st.Page(page_scan, title="Scan waste", icon="📷"),
             st.Page(page_history, title="History", icon="📊"),
             st.Page(page_profile, title="Profile", icon="👤")]
else:
    pages = [st.Page(page_login, title="Sign in", icon="🔐", default=True),
             st.Page(page_register, title="Register", icon="📝")]

st.navigation(pages).run()
