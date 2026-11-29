from fastapi import APIRouter

from src.config import config, configuration_error

router = APIRouter(tags=["public"])


@router.get("/ping")
def ping():
    return {"pong": True}


@router.get("/version")
def version():
    return config.get_version()


@router.get("/instance")
def active_instance():
    return {"name": config.instances[0].name if config.instances else None,
            "status": "unconfigured" if configuration_error else "configured",
            "detail": configuration_error}
