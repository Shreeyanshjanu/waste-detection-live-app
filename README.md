<div align="center">

# ♻️ Smart Waste Detection

**Sign in with your face, scan a waste item, earn recycling points.**

[![Live App](https://img.shields.io/badge/Live_App-Open-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)](https://shreeyansh-smart-waste.streamlit.app/)
[![API Docs](https://img.shields.io/badge/API_Docs-Open-009688?style=for-the-badge&logo=fastapi&logoColor=white)](https://waste-detection-api-d41g.onrender.com/docs)

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Frontend-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)
![Supabase](https://img.shields.io/badge/Database-Supabase-3FCF8E?logo=supabase&logoColor=white)
![ONNX](https://img.shields.io/badge/Model-YOLO_on_ONNX-005CED?logo=onnx&logoColor=white)

</div>

## 🔗 Live links

| Service | URL |
|---|---|
| Web app | https://shreeyansh-smart-waste.streamlit.app/ |
| API docs | https://waste-detection-api-d41g.onrender.com/docs |
| Health check | https://waste-detection-api-d41g.onrender.com/health |

> The API runs on Render's free plan. After a period of inactivity, the first request can take about a minute.

## ✨ Features

| | Feature |
|---|---|
| 🔐 | Face registration (with consent) and password-less face sign-in |
| 📷 | Waste classification from a camera photo or upload |
| 🏆 | Reward points per item |
| 📊 | Dashboard and scan history with a chart |
| 👤 | Profile editing, face re-enrolment and account deletion |
| ⏱️ | Sign-out after inactivity (applied on the next interaction) |

## 🏗️ Architecture

```mermaid
flowchart LR
    U([User]) --> S["Streamlit web app<br/>Streamlit Community Cloud"]
    S -- "HTTPS + JWT" --> A["FastAPI backend<br/>Render"]
    A --> F["Face matching<br/>dlib"]
    A --> M["Waste classifier<br/>YOLO on ONNX Runtime"]
    A -- "SQL over TLS" --> D[("Supabase<br/>PostgreSQL")]
```

The frontend never talks to the database and holds no database credentials.

## 🔄 How it works

```mermaid
sequenceDiagram
    actor U as User
    participant S as Streamlit
    participant A as FastAPI
    participant D as Supabase

    U->>S: Take a face photo
    S->>A: POST /face/login
    A->>D: Read stored face signatures
    A-->>S: JWT token (if a face matches)
    U->>S: Photograph a waste item
    S->>A: POST /detect
    A->>A: Classify the image
    A->>D: Save the scan and add points
    A-->>S: Waste type, confidence, points
    S-->>U: Show the result
```

## 🗄️ Database

```mermaid
erDiagram
    users ||--o| face_embeddings : has
    users ||--o{ waste_logs : creates
    users {
        bigint id PK
        text first_name
        text last_name
        text phone UK
        text email
        int total_points
    }
    face_embeddings {
        bigint id PK
        bigint user_id FK
        float_array embedding "128 values"
    }
    waste_logs {
        bigint id PK
        bigint user_id FK
        text waste_type
        float confidence
        int points_earned
        timestamptz timestamp
    }
```

## 🏆 Points

| 🥫 Metal | 🍾 Glass | 🧴 Plastic | 📄 Paper | 📦 Cardboard | Other |
|:---:|:---:|:---:|:---:|:---:|:---:|
| 15 | 12 | 10 | 8 | 8 | 2 |

Change these in `backend/config.json`.

## 🔒 Privacy and security

- The app stores a 128-number face signature, **not the face photo**.
- The API never returns face signatures. Deleting an account also deletes its signature and history.
- Row Level Security is enabled with no policies, and the `anon` and `authenticated` roles have no table access.
- The JWT secret and database URL come from environment variables. Tokens expire after 60 minutes by default.
- Face sign-in has no liveness detection, so do not use it to protect anything sensitive.

## 📡 API

| Method | Path | Auth | Description |
|---|---|:---:|---|
| GET | `/health` | | Service and database status |
| POST | `/face/register` | | `first_name`, `last_name`, `phone`, `email` (optional), `file` |
| POST | `/face/login` | | Face photo, returns a token |
| PUT | `/face/me` | 🔑 | Replace your face signature |
| POST | `/detect` | 🔑 | Classify a waste photo and award points |
| GET, PATCH, DELETE | `/users/me` | 🔑 | View, edit or delete your account |
| GET | `/users/points` | 🔑 | Your points |
| GET | `/users/history` | 🔑 | Your scan history |

## 📁 Project layout

```
backend/              FastAPI app (entry point: main.py)
  core/               config, database models, security, image checks
  services/           face matching, waste classifier
  routers/            /face, /detect, /users
  models/             best.onnx (used by the app), best.pt (source weights)
streamlit_app/        Streamlit frontend (entry point: app.py)
supabase/migrations/  SQL schema
tests/                API and UI tests
WasteDetection/       model training pipeline
```

## 💻 Run locally

**Backend**

```bash
cd backend
cp .env.example .env      # set DATABASE_URL, or delete that line to use local SQLite
pip install -r requirements.txt
pip install --no-deps face-recognition==1.3.0
uvicorn main:app --reload
```

**Frontend** (in a second terminal)

```bash
cd streamlit_app
pip install -r requirements.txt
streamlit run app.py
```

**Supabase setup:** run `supabase/migrations/001_init.sql` in the SQL editor. Run `002_upgrade_legacy_tables.sql` only if you are upgrading tables from the older version of this project.

**Tests:** with the backend running, add your own synthetic or approved images to `testdata/` (`synthetic_face_a.png`, `synthetic_face_b.png`, `waste_bottle.png`), then:

```bash
python tests/smoke_test.py http://localhost:8000 testdata
python tests/test_streamlit_ui.py
```

## 🚀 Deployment

| Service | Settings |
|---|---|
| Render | Root `backend`, health check `/health`, commands as in `render.yaml`. Set `DATABASE_URL`, `JWT_SECRET`, `ENV=production` |
| Streamlit Cloud | Main file `streamlit_app/app.py`, secret `API_URL` set to the Render URL |
