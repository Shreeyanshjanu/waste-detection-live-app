# Smart Waste Detection — YOLO + FastAPI + Streamlit + Supabase

An AI-powered recycling rewards web app. Users sign in with their face, photograph a waste item,
a YOLO classifier identifies it (plastic, metal, glass, paper, cardboard) and the user earns points.

```
Streamlit (web UI)  ──HTTPS──▶  FastAPI (Render)  ──SQL/TLS──▶  Supabase Postgres
  camera / upload                face_recognition (dlib)         users, face_embeddings,
  no DB access, no keys          YOLO classifier, JWT            waste_logs  (RLS: locked)
```

## Features
- Face registration (with consent) and password-less face login
- Waste classification with points (configurable in `backend/config.json`)
- Dashboard, scan history with chart, profile edit, face re-enrolment, account deletion
- Auto sign-out after inactivity (kiosk behaviour from the original Flutter app)

## Privacy & security
- Raw face photos are **never stored**; only a 128-float embedding in a separate `face_embeddings` table.
- The API never returns embeddings. Deleting an account cascades to embeddings and logs.
- Supabase tables have Row Level Security enabled with no policies and `anon`/`authenticated`
  privileges revoked, so the public Supabase API keys cannot read anything. Only the backend
  (via `DATABASE_URL`) has access. The frontend has no database credentials.
- JWT secret comes from the `JWT_SECRET` env var; tokens expire (default 60 min).

## Project layout
```
backend/            FastAPI app (entry: main.py → `uvicorn main:app`)
  core/             config, database models, security (JWT), image validation
  services/         face embedding/matching, YOLO detector
  routers/          /face, /detect, /users
  scripts/          optional legacy SQLite → Supabase migration
  models/best.pt    YOLO classification weights
streamlit_app/      Streamlit frontend (entry: app.py)
supabase/migrations SQL schema
tests/              API smoke test and Streamlit UI test (synthetic faces)
WasteDetection/     original model training pipeline
```

## API
| Method | Path | Auth | Description |
|---|---|---|---|
| GET | `/health` | – | Liveness + DB check |
| POST | `/face/register` | – | form: first_name, last_name, phone, email?, file |
| POST | `/face/login` | – | file → JWT |
| PUT | `/face/me` | Bearer | re-enrol face |
| POST | `/detect` | Bearer | classify waste image, award points |
| GET/PATCH/DELETE | `/users/me` | Bearer | profile |
| GET | `/users/points`, `/users/history` | Bearer | points and history |

Interactive docs: `/docs`.

## Run locally
```bash
# 1. Database: run supabase/migrations/*.sql in the Supabase SQL editor (or omit DATABASE_URL for local SQLite)
cd backend
cp .env.example .env      # set DATABASE_URL (Supabase session pooler URI) and JWT_SECRET
pip install -r requirements.txt   # Windows: use `pip install face_recognition dlib` if dlib-bin fails
uvicorn main:app --reload

# 2. Frontend
cd streamlit_app
pip install -r requirements.txt
streamlit run app.py      # API_URL defaults to http://localhost:8000
```

Tests (backend running): `python tests/smoke_test.py http://localhost:8000 testdata` and
`python tests/test_streamlit_ui.py`. Test images must be synthetic or approved.

## Deploy
- **Render**: Blueprint from `render.yaml` (root `backend`, health check `/health`). Set `DATABASE_URL`.
- **Streamlit Community Cloud**: main file `streamlit_app/app.py`, secret `API_URL = "https://<render-app>.onrender.com"`.
