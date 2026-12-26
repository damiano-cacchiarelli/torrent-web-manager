"""Short SQLite transactions. No network I/O while holding a write lock."""
import os
from collections import Counter
from contextlib import contextmanager
from pathlib import Path
from threading import Lock
from time import time
from uuid import uuid4

from fastapi import HTTPException
from sqlalchemy import Column, Float, Integer, MetaData, String, Table, URL, create_engine, select
from sqlalchemy.pool import NullPool

metadata = MetaData()
_lock = Lock()
_engine = None


def database():
    return Path(os.getenv("TWM_TASK_DB", "media-tasks.sqlite3") + ".bulk.sqlite3").resolve()


def engine():
    global _engine
    with _lock:
        path = str(database())
        if _engine is None or _engine.url.database != path:
            candidate = create_engine(URL.create("sqlite", database=path), poolclass=NullPool,
                                      connect_args={"timeout": 10})
            with candidate.begin() as db:
                db.exec_driver_sql("BEGIN IMMEDIATE")
                metadata.create_all(db)
            _engine = candidate
        return _engine


groups = Table(
    "bulk_groups_v1", metadata,
    Column("id", String, primary_key=True),
    Column("instance", String, nullable=False, index=True),
    Column("endpoint", String, nullable=False),
    Column("action", String, nullable=False),
    Column("location", String),
    Column("created", Float, nullable=False),
    Column("state", String, nullable=False, index=True),
    Column("attempt", Integer, nullable=False, default=1),
)
items = Table(
    "bulk_items_v1", metadata,
    Column("id", String, primary_key=True),
    Column("group_id", String, nullable=False, index=True),
    Column("position", Integer, nullable=False),
    Column("hash", String, nullable=False),
    Column("name", String, nullable=False),
    Column("source", String),
    Column("plan", String, nullable=False),
    Column("state", String, nullable=False),
    Column("polls", Integer, nullable=False, default=0),
)
ACTIVE = ("running", "paused")
WAITING = ("queued", "retry_check")
PENDING = (*WAITING, "stopping", "removing", "moving", "checking", "verifying", "check_queued")
FAILED = ("failed", "check_failed")


@contextmanager
def write():
    with engine().begin() as db:
        db.exec_driver_sql("BEGIN IMMEDIATE")
        yield db


def create(instance, endpoint, action, location, rows):
    key = uuid4().hex
    with write() as db:
        expired = select(groups.c.id).where(groups.c.state == "preview", groups.c.created < time() - 3600)
        db.execute(items.delete().where(items.c.group_id.in_(expired)))
        db.execute(groups.delete().where(groups.c.state == "preview", groups.c.created < time() - 3600))
        db.execute(groups.insert().values(id=key, instance=instance, endpoint=endpoint, action=action,
                                          location=location, created=time(), state="preview"))
        db.execute(items.insert(), [dict(row, id=uuid4().hex, group_id=key, position=i)
                                    for i, row in enumerate(rows)])
    return status(instance, key)


def find(db, instance, key):
    group = db.execute(select(groups).where(groups.c.instance == instance, groups.c.id == key)).mappings().first()
    if not group:
        raise HTTPException(404, "Operation not found.")
    return group


def status(instance, key):
    with engine().connect() as db:
        db.exec_driver_sql("BEGIN")
        group = find(db, instance, key)
        rows = db.execute(select(items).where(items.c.group_id == key).order_by(items.c.position)).mappings().all()
    counts = Counter(row.state for row in rows)
    return {k: v for k, v in group.items() if k != "endpoint"} | {
        "items": [{k: v for k, v in row.items() if k not in {"group_id", "position", "polls"}} for row in rows],
        "counts": counts, "processed": len(rows) - sum(counts[s] for s in PENDING),
        "retryable": sum(counts[s] for s in FAILED),
    }


def history(instance):
    if not database().exists():
        return []
    with engine().connect() as db:
        rows = db.execute(select(groups.c.id, groups.c.action, groups.c.created, groups.c.state)
                          .where(groups.c.instance == instance, groups.c.state != "preview")
                          .order_by(groups.c.state.in_(ACTIVE).desc(), groups.c.created.desc()).limit(20))
        return [dict(row) for row in rows.mappings()]


def finish_if_idle(db, key):
    if not db.scalar(select(items.c.id).where(items.c.group_id == key, items.c.state.in_(PENDING)).limit(1)):
        db.execute(groups.update().where(groups.c.id == key).values(state="finished"))


def command(instance, key, action, attempt=None):
    with write() as db:
        group = find(db, instance, key)
        member = items.c.group_id == key
        if action == "cancel":
            if group.state in ACTIVE and attempt == group.attempt:
                db.execute(items.update().where(member, items.c.state.in_(WAITING)).values(state="cancelled"))
                finish_if_idle(db, key)
        elif (action == "submit" and group.state == "preview") or (
                action == "retry" and group.state == "finished" and attempt == group.attempt):
            if db.scalar(select(groups.c.id).where(groups.c.instance == instance, groups.c.state.in_(ACTIVE))):
                raise HTTPException(409, "Another group is active. Open Operations.")
            if action == "retry":
                for failed, waiting in zip(FAILED, WAITING):
                    db.execute(items.update().where(member, items.c.state == failed).values(state=waiting, polls=0))
            elif time() - group.created > 3600:
                raise HTTPException(409, "Preview expired. Review the selection again.")
            db.execute(groups.update().where(groups.c.id == key).values(
                state="running", attempt=group.attempt + int(action == "retry")))
            finish_if_idle(db, key)
    return status(instance, key)


def active_groups():
    if not database().exists():
        return []
    with engine().connect() as db:
        return db.execute(select(groups).where(groups.c.state.in_(ACTIVE))).mappings().all()


def next_item(key):
    with engine().connect() as db:
        return db.execute(select(items).where(items.c.group_id == key, items.c.state.in_(PENDING))
                          .order_by(items.c.position).limit(1)).mappings().first()


def transition(row, state, *, expected=None):
    """Claim the exact observed phase. A concurrent cancellation can win before dispatch."""
    with write() as db:
        result = db.execute(items.update().where(items.c.id == row.id, items.c.state == (expected or row.state))
                            .values(state=state, polls=row.polls + 1 if state == row.state else 0))
        if result.rowcount and state not in PENDING:
            finish_if_idle(db, row.group_id)
        return bool(result.rowcount)


def connection(key, state):
    with write() as db:
        db.execute(groups.update().where(groups.c.id == key, groups.c.state.in_(ACTIVE),
                                         groups.c.state != state).values(state=state))
