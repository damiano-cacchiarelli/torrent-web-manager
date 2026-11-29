import os
from pathlib import Path
from threading import Lock

from sqlalchemy import Boolean, Column, Integer, MetaData, String, Table, URL, create_engine

metadata = MetaData()
media_tasks = Table(
    "media_tasks_v1", metadata,
    Column("sequence", Integer, primary_key=True),
    Column("id", String(36), nullable=False, unique=True),
    Column("title", String(300), nullable=False),
    Column("category", String(12), nullable=False),
    Column("completed", Boolean, nullable=False),
)
_lock = Lock()
_engine = None


def task_engine():
    global _engine
    with _lock:
        if _engine is None:
            path = Path(os.getenv("TWM_TASK_DB", "media-tasks.sqlite3")).resolve()
            candidate = create_engine(URL.create("sqlite", database=str(path)),
                                      connect_args={"timeout": 10})
            try:
                metadata.create_all(candidate)
            except Exception:
                candidate.dispose()
                raise
            _engine = candidate
    return _engine
