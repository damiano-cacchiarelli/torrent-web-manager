import os
from pathlib import Path
from threading import Lock

from sqlalchemy import JSON, Boolean, Column, Integer, MetaData, String, Table, Text, URL, create_engine, inspect

metadata = MetaData()
media_tasks = Table(
    "media_tasks_v1", metadata,
    Column("sequence", Integer, primary_key=True),
    Column("id", String(36), nullable=False, unique=True),
    Column("title", String(300), nullable=False),
    Column("category", String(12), nullable=False),
    Column("completed", Boolean, nullable=False),
    Column("description", Text, nullable=False, server_default=""),
    Column("magnet_links", JSON, nullable=False, server_default="[]"),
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
                with candidate.begin() as db:
                    # Serialize initialization across processes sharing the same SQLite file.
                    db.exec_driver_sql("BEGIN IMMEDIATE")
                    metadata.create_all(db)
                    columns = {column["name"] for column in inspect(db).get_columns(media_tasks.name)}
                    if "description" not in columns:
                        db.exec_driver_sql("ALTER TABLE media_tasks_v1 ADD COLUMN description TEXT NOT NULL DEFAULT ''")
                    if "magnet_links" not in columns:
                        db.exec_driver_sql("ALTER TABLE media_tasks_v1 ADD COLUMN magnet_links JSON NOT NULL DEFAULT '[]'")
            except Exception:
                candidate.dispose()
                raise
            _engine = candidate
    return _engine
