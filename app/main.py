from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates

from . import auth, export, pages
from .db import initialize


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize()
    auth.bootstrap()
    yield


app = FastAPI(
    title="MiniWiki",
    version="1.0",
    description=(
        "Сначала выполните POST /api/login. Браузер отправляет cookie автоматически. "
        "reader читает страницы с тегом public, editor ведёт все страницы, "
        "admin дополнительно создаёт пользователей и выгружает базу."
    ),
    lifespan=lifespan,
)
base = Path(__file__).parent
templates = Jinja2Templates(directory=base / "templates")
app.mount("/static", StaticFiles(directory=base / "static"), name="static")
app.include_router(pages.router)
app.include_router(auth.router)
app.include_router(export.router)


@app.exception_handler(RequestValidationError)
async def invalid_input(request: Request, error: RequestValidationError):
    # Не возвращаем введённое значение: оно может содержать пароль.
    details = [
        {key: item[key] for key in ("loc", "msg", "type")} for item in error.errors()
    ]
    return JSONResponse({"detail": details}, status_code=422)


@app.middleware("http")
async def security_headers(request: Request, call_next):
    response = await call_next(request)
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    if request.url.path == "/":
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; object-src 'none'; base-uri 'none'; "
            "form-action 'self'; frame-ancestors 'none'"
        )
    response.headers["X-Content-Type-Options"] = "nosniff"
    return response


@app.get("/", include_in_schema=False)
def index(request: Request):
    return templates.TemplateResponse(request, "index.html", {"name": app.title})


@app.get("/health", tags=["Сервис"], summary="Проверить состояние сервиса")
def health() -> dict[str, str]:
    return {"status": "ok"}
