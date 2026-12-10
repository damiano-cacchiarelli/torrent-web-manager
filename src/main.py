import logging
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

import qbittorrentapi as qbt
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from requests.exceptions import Timeout
from sqlalchemy.exc import SQLAlchemyError

from src.api.router import api_router
from src.config import config, configuration_error
from src.console_logging import configure_console_logging
from src.services.client_manager import log_client_failure

logger = logging.getLogger(__name__)
storage_logger = logging.getLogger("src.services.task_storage")


@asynccontextmanager
async def lifespan(app):
    configure_console_logging()
    instance = config.instances[0].name if config.instances else None
    logger.info("Service started instance=%r", instance)
    if configuration_error:
        logger.error("Configuration unavailable. %s", configuration_error)
    yield


app = FastAPI(title="Torrent Web Manager", lifespan=lifespan)


def operation_name(request):
    return getattr(request.scope.get("route"), "name", "unknown")


@app.exception_handler(qbt.APIError)
async def client_failure(request, exc):
    if isinstance(exc, (qbt.LoginFailed, qbt.HTTP401Error, qbt.HTTP403Error)):
        code, outcome = 502, "access_denied"
        message = "qBittorrent denied access. Check the configured credentials and Web UI permissions."
    elif isinstance(exc, qbt.HTTP404Error):
        code, outcome = 404, "not_found"
        message = "qBittorrent could not find the selected resource."
    elif isinstance(exc, qbt.HTTP4XXError):
        code, outcome = 409, "rejected"
        message = "qBittorrent rejected the operation. Check the selected torrent and input."
    elif isinstance(exc.__context__, Timeout):
        code, outcome = 504, "timeout"
        message = "qBittorrent timed out. Refresh to check the current state."
    else:
        code, outcome = 503, "unavailable"
        message = "Cannot reach qBittorrent. Check its Web UI address and availability."
    log_client_failure(operation_name(request), request.query_params.get("client_name"), outcome, exc)
    return JSONResponse({"detail": message}, status_code=code)


@app.exception_handler(SQLAlchemyError)
async def storage_failure(request, exc):
    original = getattr(exc, "orig", None)
    sqlite_error = getattr(original, "sqlite_errorname", None) if isinstance(original, sqlite3.Error) else None
    storage_logger.error("Task storage unavailable operation=%s error=%s sqlite_error=%s",
                         operation_name(request), type(exc).__name__, sqlite_error)
    return JSONResponse({"detail": "Task storage is unavailable. Check the database path and write permissions."},
                        status_code=503)


@app.exception_handler(NotImplementedError)
async def unsupported_client(request, exc):
    log_client_failure(operation_name(request), request.query_params.get("client_name"), "unsupported", exc)
    return JSONResponse({"detail": "This qBittorrent Web API version does not support the operation."},
                        status_code=502)


app.include_router(api_router)
ui_directory = Path(__file__).parent / "web-ui" / "dist"
if ui_directory.is_dir():
    app.mount("/", StaticFiles(directory=ui_directory, html=True), name="ui")
