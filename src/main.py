import logging
import sqlite3
from contextlib import asynccontextmanager
from pathlib import Path

import qbittorrentapi as qbt
from fastapi import FastAPI
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from requests.exceptions import Timeout
from sqlalchemy.exc import SQLAlchemyError

from src.api.logs import Viewer
from src.api.router import api_router
from src.config import config, configuration_error
from src.console_logging import configure_console_logging
from src.services.bulk import Worker
from src.services.log_archive import Archive, Policy
from src.services.log_events import Observations, begin_request, current, make_event, report

logger = logging.getLogger("src")
storage_logger = logging.getLogger("src.services.task_storage")


@asynccontextmanager
async def lifespan(app):
    configure_console_logging()
    app.state.observations = Observations()
    worker = app.state.bulk = Worker()
    if config.instances and not configuration_error:
        worker.thread.start()
    policy = Policy.load()
    archive = app.state.archive = Archive(policy) if policy else None
    if archive:
        archive.thread.start()
        logger.addHandler(archive)
    try:
        instance = config.instances[0].name if config.instances else None
        report(make_event("service", "startup", "started", instance=instance))
        if configuration_error:
            report(make_event("service", "configuration", "configuration_error", level=logging.ERROR))
        else:
            report(make_event("service", "configuration", "configured", instance=instance))
        yield
    finally:
        if worker.thread.is_alive():
            worker.stop()
        report(make_event("service", "shutdown", "stopped"))
        if archive:
            logger.removeHandler(archive)
            archive.stop()
            app.state.archive = None


app = FastAPI(title="Torrent Web Manager", lifespan=lifespan)
app.state.observations = Observations()


def operation_name(request):
    route = request.scope.get("route")
    return route.name if getattr(route, "path", "").startswith("/api/") else "unknown"


@app.middleware("http")
async def diagnostics(request, call_next):
    path = request.scope["path"]
    if not path.startswith("/api/"):
        return await call_next(request)
    op = begin_request(request)
    token = current.set(op)
    adding = path in {"/api/torrents/add", "/api/torrents/add-file"} and request.method == "POST"
    try:
        if adding:
            op.emit("torrents", "add_torrent", "received")
        try:
            response = await call_next(request)
        except Exception:
            # A traceback can contain links, SQL parameters or upstream credentials.
            op.outcome = "unknown"
            response = JSONResponse({"detail": "Internal service error."}, status_code=500)
        code = response.status_code
        name = operation_name(request)
        if adding:
            response.headers["X-Operation-ID"] = op.id
        if code >= 400 or request.method not in {"GET", "HEAD"}:
            component = "tasks" if path.startswith("/api/tasks") else (
                "torrents" if path.startswith("/api/torrents") else "api")
            fallback = {404: "not_found", 409: "rejected", 422: "invalid", 503: "unavailable"}
            outcome = op.outcome or fallback.get(code, "failed" if code >= 400 else "success")
            level = logging.ERROR if code >= 500 else logging.WARNING if code >= 400 else logging.INFO
            op.emit(component, name, outcome, code, level)
            if adding and outcome in {"accepted_pending", "unknown", "timeout", "unavailable"}:
                request.app.state.observations.remember(op)
        return response
    finally:
        current.reset(token)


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
    current.get().outcome = outcome
    request.app.state.observations.disconnect(current.get().instance)
    return JSONResponse({"detail": message}, status_code=code)


@app.exception_handler(SQLAlchemyError)
async def storage_failure(request, exc):
    current.get().outcome = "storage_error"
    original = getattr(exc, "orig", None)
    sqlite_error = getattr(original, "sqlite_errorname", None) if isinstance(original, sqlite3.Error) else None
    storage_logger.error("Storage unavailable operation=%s error=%s sqlite_error=%s",
                         operation_name(request), type(exc).__name__, sqlite_error)
    if request.url.path.startswith("/api/torrents/bulk"):
        return JSONResponse({"detail": "Queue storage is unavailable. Check the database directory."}, status_code=503)
    return JSONResponse({"detail": "Task storage is unavailable. Check the database path and write permissions."},
                        status_code=503)


@app.exception_handler(NotImplementedError)
async def unsupported_client(request, exc):
    current.get().outcome = "unsupported"
    return JSONResponse({"detail": "This qBittorrent Web API version does not support the operation."},
                        status_code=502)


app.include_router(api_router)
ui_directory = Path(__file__).parent / "web-ui" / "dist"
if ui_directory.is_dir():
    @app.api_route("/logs.html", methods=["GET", "HEAD"], include_in_schema=False)
    async def logs_page(archive: Viewer):
        return FileResponse(ui_directory / "logs.html", headers={"Cache-Control": "no-store"})

    app.mount("/", StaticFiles(directory=ui_directory, html=True), name="ui")
