from enum import Enum
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, StringConstraints
from sqlalchemy import select, update
from sqlalchemy.dialects.sqlite import insert

from src.services.task_storage import media_tasks, task_engine

router = APIRouter(tags=["media tasks"])


class Category(str, Enum):
    FILES = "Files"
    MOVIES = "Movies"
    TV_SERIES = "TV Series"
    MUSIC = "Music"


class NewTask(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    category: Category
    request_id: UUID | None = None


class Completion(BaseModel):
    completed: bool


class Task(BaseModel):
    id: UUID
    title: str
    category: Category
    completed: bool


@router.get("", response_model=list[Task])
def list_tasks():
    with task_engine().connect() as db:
        return db.execute(select(media_tasks).order_by(media_tasks.c.sequence)).mappings().all()


@router.post("", response_model=Task)
def create_task(task: NewTask):
    task_id = str(task.request_id or uuid4())
    with task_engine().begin() as db:
        db.execute(insert(media_tasks).values(id=task_id, title=task.title, category=task.category.value,
                                             completed=False).on_conflict_do_nothing(index_elements=["id"]))
        row = db.execute(select(media_tasks).where(media_tasks.c.id == task_id)).mappings().one()
        if row.title != task.title or row.category != task.category.value:
            raise HTTPException(409, "A different task already uses this request ID.")
    return row


@router.patch("/{task_id}", response_model=Task)
def set_completion(task_id: UUID, change: Completion):
    with task_engine().begin() as db:
        query = update(media_tasks).where(media_tasks.c.id == str(task_id)).values(completed=change.completed)
        row = db.execute(query.returning(*media_tasks.c)).mappings().one_or_none()
        if row is None:
            raise HTTPException(404, "Media task no longer exists.")
    return row
