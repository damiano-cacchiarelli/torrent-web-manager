from fastapi import APIRouter, Request

from src.config import config, configuration_error

router = APIRouter(tags=["public"])


@router.get("/ping")
def ping():
    return {"pong": True}


@router.get("/version")
def version(request: Request):
    archive = getattr(request.app.state, "archive", None)
    return {**config.get_version(), "log_viewer_enabled": bool(archive and archive.files.policy.viewer)}


@router.get("/instance")
def active_instance():
    return {"name": config.instances[0].name if config.instances else None,
            "status": "unconfigured" if configuration_error else "configured",
            "detail": configuration_error}
