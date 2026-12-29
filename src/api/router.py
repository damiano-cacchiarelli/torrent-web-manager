from fastapi import APIRouter
from src.api import bulk, logs, torrents, public, tasks

api_router = APIRouter(prefix="/api")

api_router.include_router(bulk.router, prefix="/torrents/bulk")
api_router.include_router(torrents.router, prefix="/torrents")
api_router.include_router(public.router)
api_router.include_router(tasks.router, prefix="/tasks")
api_router.include_router(logs.router, prefix="/logs")
