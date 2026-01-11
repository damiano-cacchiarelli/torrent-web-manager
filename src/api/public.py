from fastapi import APIRouter
from src.config import config

router = APIRouter(tags=["public"])

@router.get("/ping")
def ping():
    return {"pong": True}

@router.get("/version")
def version():
    return config.get_version()