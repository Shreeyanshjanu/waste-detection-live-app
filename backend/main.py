"""FastAPI entry point: `uvicorn main:app` from the backend/ directory."""
import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import OperationalError, SQLAlchemyError

from core.config import get_settings
from core.database import engine, init_db
from routers import detect, face_auth, users

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("api")
settings = get_settings()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    log.info("API started (db=%s)", engine.url.get_backend_name())
    yield


app = FastAPI(title="Smart Waste Detection API", version="2.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins,
                   allow_methods=["*"], allow_headers=["*"])


@app.exception_handler(OperationalError)
async def db_unavailable(_: Request, exc: OperationalError):
    log.error("Database connection error: %s", exc.orig)
    return JSONResponse(status_code=503, content={"detail": "Database unavailable, try again shortly"})


@app.exception_handler(SQLAlchemyError)
async def db_error(_: Request, exc: SQLAlchemyError):
    log.exception("Database error")
    return JSONResponse(status_code=500, content={"detail": "Database error"})


app.include_router(face_auth.router)
app.include_router(detect.router)
app.include_router(users.router)


@app.get("/", tags=["Health"])
def root():
    return {"message": "Smart Waste Detection API", "docs": "/docs"}


@app.get("/health", tags=["Health"])
def health():
    try:
        with engine.connect() as conn:
            conn.execute(text("select 1"))
        db_ok = True
    except Exception as e:  # noqa: BLE001
        log.warning("Health DB check failed: %s", e)
        db_ok = False
    return JSONResponse(status_code=200 if db_ok else 503,
                        content={"status": "ok" if db_ok else "degraded", "database": db_ok})
