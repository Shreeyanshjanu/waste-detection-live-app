from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from database import Base, engine
from routers import auth, detect, rewards, face_auth
import json

app = FastAPI(title="Waste Detection API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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