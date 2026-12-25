"""One-off copy of the legacy SQLite database (users.face_encoding JSON) into Supabase.

Reads the legacy file read-only and never modifies or deletes it.
Usage (from backend/):  DATABASE_URL=postgresql://... python scripts/migrate_sqlite_to_supabase.py waste.db
"""
import json
import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from core.database import FaceEmbedding, SessionLocal, User, WasteLog  # noqa: E402


def main(path: str) -> None:
    src = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
    src.row_factory = sqlite3.Row
    db = SessionLocal()
    id_map: dict[int, int] = {}
    try:
        for r in src.execute("select * from users"):
            if db.query(User).filter_by(phone=r["phone"]).first():
                print(f"skip existing phone for legacy user {r['id']}")
                continue
            u = User(first_name=r["first_name"], last_name=r["last_name"], phone=r["phone"],
                     email=r["email"], total_points=r["total_points"] or 0)
            if r["face_encoding"]:
                emb = json.loads(r["face_encoding"])
                if len(emb) == 128:
                    u.face = FaceEmbedding(embedding=[float(x) for x in emb])
            db.add(u)
            db.flush()
            id_map[r["id"]] = u.id
        for r in src.execute("select * from waste_logs"):
            if r["user_id"] not in id_map:
                print(f"skip orphan log {r['id']}")
                continue
            db.add(WasteLog(user_id=id_map[r["user_id"]], waste_type=r["waste_type"],
                            confidence=r["confidence"], points_earned=r["points_earned"]))
        db.commit()
        print(f"migrated users={len(id_map)}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
        src.close()


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "waste.db")
