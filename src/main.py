from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from src.api.router import api_router

app = FastAPI()

app.include_router(api_router)

app.mount(
    "/",
    StaticFiles(directory="src/web-ui", html=True),
    name="ui"
)
