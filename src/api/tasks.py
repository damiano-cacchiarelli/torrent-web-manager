from enum import Enum
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import AfterValidator, BaseModel, Field, StringConstraints
from sqlalchemy import delete, select, update
from sqlalchemy.dialects.sqlite import insert

from src.services.task_storage import media_tasks, task_engine
from src.services.torrent_links import torrent_link_hash

router = APIRouter(tags=["media tasks"])


class Category(str, Enum):
    FILES = "Files"
    MOVIES = "Movies"
    TV_SERIES = "TV Series"
    MUSIC = "Music"


def validate_magnet(link: str) -> str:
    try:
        if torrent_link_hash(link) is not None:
            return link
    except ValueError:
        pass
    raise ValueError("Enter a valid magnet link.") from None


MagnetLink = Annotated[str, StringConstraints(strip_whitespace=True), AfterValidator(validate_magnet)]


class TaskDetails(BaseModel):
    title: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=300)]
    category: Category
    description: str = Field(default="", max_length=4000)
    magnet_links: list[MagnetLink] = Field(default_factory=list)


class NewTask(TaskDetails):
    request_id: UUID | None = None


class Completion(BaseModel):
    completed: bool


class Task(TaskDetails):
    id: UUID
    completed: bool


@router.get("", response_model=list[Task])
def list_tasks():
    with task_engine().connect() as db:
        return db.execute(select(media_tasks).order_by(media_tasks.c.sequence)).mappings().all()


@router.post("", response_model=Task)
def create_task(task: NewTask):
    task_id = str(task.request_id or uuid4())
    details = task.model_dump(exclude={"request_id"}, mode="json")
    with task_engine().begin() as db:
        query = insert(media_tasks).values(id=task_id, completed=False, **details)
        db.execute(query.on_conflict_do_nothing(index_elements=["id"]))
        row = db.execute(select(media_tasks).where(media_tasks.c.id == task_id)).mappings().one()
        if any(row[key] != value for key, value in details.items()):
            raise HTTPException(409, "A different task already uses this request ID.")
    return row


@router.patch("/{task_id}", response_model=Task)
def set_completion(task_id: UUID, change: Completion):
    return save_task_changes(task_id, change.model_dump())


@router.put("/{task_id}", response_model=Task)
def edit_task(task_id: UUID, details: TaskDetails):
    return save_task_changes(task_id, details.model_dump(mode="json"))


def save_task_changes(task_id: UUID, values: dict):
    with task_engine().begin() as db:
        query = update(media_tasks).where(media_tasks.c.id == str(task_id)).values(**values)
        row = db.execute(query.returning(media_tasks)).mappings().one_or_none()
        if row is None:
            raise HTTPException(404, "Media task no longer exists.")
    return row


@router.delete("/{task_id}")
def delete_task(task_id: UUID):
    with task_engine().begin() as db:
        query = delete(media_tasks).where(media_tasks.c.id == str(task_id)).returning(media_tasks.c.id)
        deleted_id = db.execute(query).scalar_one_or_none()
        if deleted_id is None:
            raise HTTPException(404, "Media task no longer exists.")
    return {"id": deleted_id}
