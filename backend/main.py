from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import Base, engine
from routers import auth, detect, rewards, face_auth
import json
import os
import gdown

app = FastAPI(title="Waste Detection API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Download model if not exists ─────────────────────────
MODEL_PATH = "models/best.pt"
GDRIVE_FILE_ID = os.environ.get("MODEL_FILE_ID", "")

if not os.path.exists(MODEL_PATH):
    os.makedirs("models", exist_ok=True)
    if GDRIVE_FILE_ID:
        print("Downloading model from Google Drive...")
        gdown.download(
            f"https://drive.google.com/uc?id={GDRIVE_FILE_ID}",
            MODEL_PATH,
            quiet=False
        )
        print("Model downloaded ✅")

with open("config.json") as f:
    config = json.load(f)

Base.metadata.create_all(bind=engine)

app.include_router(auth.router)
app.include_router(detect.router)
app.include_router(rewards.router)
app.include_router(face_auth.router)

@app.get("/")
def root():
    return {"message": "Waste Detection API is running ✅"}