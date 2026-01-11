from fastapi import APIRouter
from src.api import torrents, public

api_router = APIRouter(prefix="/api")

api_router.include_router(torrents.router, prefix="/torrents")
api_router.include_router(public.router)