from pathlib import Path

import qbittorrentapi as qbt
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from requests.exceptions import Timeout
from sqlalchemy.exc import SQLAlchemyError

from src.api.router import api_router

app = FastAPI(title="Torrent Web Manager")


@app.exception_handler(qbt.APIError)
async def client_failure(request, exc):
    if isinstance(exc, (qbt.LoginFailed, qbt.HTTP401Error, qbt.HTTP403Error)):
        code, message = 502, "qBittorrent denied access. Check the configured credentials and Web UI permissions."
    elif isinstance(exc, qbt.HTTP404Error):
        code, message = 404, "qBittorrent could not find the selected resource."
    elif isinstance(exc, qbt.HTTP4XXError):
        code, message = 409, "qBittorrent rejected the operation. Check the selected torrent and input."
    elif isinstance(exc.__context__, Timeout):
        code, message = 504, "qBittorrent timed out. Refresh to check the current state."
    else:
        code, message = 503, "Cannot reach qBittorrent. Check its Web UI address and availability."
    return JSONResponse({"detail": message}, status_code=code)


@app.exception_handler(SQLAlchemyError)
async def storage_failure(request, exc):
    return JSONResponse({"detail": "Task storage is unavailable. Check the database path and write permissions."},
                        status_code=503)


@app.exception_handler(NotImplementedError)
async def unsupported_client(request, exc):
    return JSONResponse({"detail": "This qBittorrent Web API version does not support the operation."},
                        status_code=502)


app.include_router(api_router)
app.mount("/", StaticFiles(directory=Path(__file__).parent / "web-ui", html=True), name="ui")
