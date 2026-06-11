from collections.abc import Generator
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import get_settings


class Base(DeclarativeBase):
    pass


_engine = None
_session_local: sessionmaker[Session] | None = None
_current_database_url: str | None = None


def _sqlite_connect_args(database_url: str) -> dict[str, bool]:
    if database_url.startswith("sqlite"):
        return {"check_same_thread": False}
    return {}


def _ensure_sqlite_parent(database_url: str) -> None:
    if not database_url.startswith("sqlite:///"):
        return

    db_path = database_url.replace("sqlite:///", "", 1)
    if db_path in (":memory:", ""):
        return

    Path(db_path).parent.mkdir(parents=True, exist_ok=True)


def get_engine():
    global _current_database_url, _engine, _session_local

    database_url = get_settings().database_url
    if _engine is None or _current_database_url != database_url:
        _ensure_sqlite_parent(database_url)
        _engine = create_engine(
            database_url,
            connect_args=_sqlite_connect_args(database_url),
            future=True,
        )
        _session_local = sessionmaker(
            bind=_engine,
            autoflush=False,
            autocommit=False,
            expire_on_commit=False,
            class_=Session,
        )
        _current_database_url = database_url

    return _engine


def get_session_local() -> sessionmaker[Session]:
    get_engine()
    if _session_local is None:
        raise RuntimeError("Database session is not initialized")
    return _session_local


def initialize_database() -> None:
    from app.models.research_run import ResearchRun

    _ = ResearchRun
    Base.metadata.create_all(bind=get_engine())


def get_db() -> Generator[Session, None, None]:
    session = get_session_local()()
    try:
        yield session
    finally:
        session.close()
