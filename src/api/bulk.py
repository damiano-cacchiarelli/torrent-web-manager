from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from src.api.torrents import identify_operation
from src.services import bulk, bulk_storage as store
from src.services.log_events import current


def private(response: Response):
    response.headers["Cache-Control"] = "no-store"


router = APIRouter(tags=["bulk"], dependencies=[Depends(identify_operation), Depends(private)])


class Target(BaseModel):
    hash: str = Field(pattern=r"^(?:[a-fA-F0-9]{40}|[a-fA-F0-9]{64})$")
    name: str
    source: str | None


class Selection(BaseModel):
    action: Literal["move", "stop", "remove"]
    location: str | None = None
    items: list[Target] = Field(min_length=1)


class Attempt(BaseModel):
    attempt: int = Field(ge=1)


@router.post("/preview")
def bulk_preview(client_name: str, body: Selection):
    targets = [dict(item.model_dump(), hash=item.hash.lower()) for item in body.items]
    if len({item["hash"] for item in targets}) != len(targets):
        raise HTTPException(422, "Duplicate torrent in selection.")
    location = (body.location or "").strip() if body.action == "move" else None
    if body.action == "move" and not bulk.valid_path(location, bulk.path_type(location)):
        raise HTTPException(422, "Enter an absolute directory on the qBittorrent host.")
    result = bulk.preview(client_name, body.action, location, targets)
    current.get().id = result["id"]
    return result


@router.get("")
def bulk_history(client_name: str):
    return store.history(client_name)


@router.get("/{key}")
def bulk_status(client_name: str, key: str):
    return store.status(client_name, key)


def command(request, client_name, key, action, attempt=None):
    result = store.command(client_name, key, action, attempt)
    current.get().id = result["id"]
    worker = getattr(request.app.state, "bulk", None)
    if worker:
        worker.wake.set()
    return result


@router.post("/{key}/submit")
def bulk_submit(request: Request, client_name: str, key: str):
    return command(request, client_name, key, "submit")


@router.post("/{key}/cancel")
def bulk_cancel(request: Request, client_name: str, key: str, body: Attempt):
    return command(request, client_name, key, "cancel", body.attempt)


@router.post("/{key}/retry")
def bulk_retry(request: Request, client_name: str, key: str, body: Attempt):
    return command(request, client_name, key, "retry", body.attempt)
