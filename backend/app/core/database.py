from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from .config import settings


def _database_url() -> str:
    url = settings.DATABASE_URL
    if url.startswith("sqlite"):
        prefix, _, path = url.partition("///")
        if path and not Path(path).is_absolute():
            backend_root = Path(__file__).resolve().parents[2]
            resolved = (backend_root / path.replace("./", "")).resolve()
            return f"{prefix}///{resolved.as_posix()}"
    return url


connect_args = {"check_same_thread": False} if settings.DATABASE_URL.startswith("sqlite") else {}

engine = create_engine(_database_url(), connect_args=connect_args)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
