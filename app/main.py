from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import pages
from .db import initialize


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize()
    yield


app = FastAPI(
    title="MiniWiki",
    version="1.0",
    description="База знаний в Markdown",
    lifespan=lifespan,
)
base = Path(__file__).parent
templates = Jinja2Templates(directory=base / "templates")
app.mount("/static", StaticFiles(directory=base / "static"), name="static")
app.include_router(pages.router)


@app.get("/", include_in_schema=False)
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {"name": app.title})


@app.get("/health", tags=["Сервис"], summary="Проверить состояние сервиса")
def health() -> dict[str, str]:
    return {"status": "ok"}
