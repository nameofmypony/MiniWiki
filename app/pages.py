import sqlite3

from fastapi import APIRouter, HTTPException

from .content import Draft, Page, PageInput, Summary, render
from .db import DB

router = APIRouter(prefix="/api", tags=["Страницы"])
missing = {404: {"description": "Страница не найдена"}}
conflict = {409: {"description": "Этот путь уже занят"}}


@router.post("/preview", summary="Предпросмотр Markdown без сохранения")
def preview(data: Draft) -> dict[str, str]:
    return {"html": render(data.markdown)}


@router.get("/pages", summary="Получить список страниц")
def pages(db: DB) -> list[Summary]:
    rows = db.execute("SELECT id, path, title, updated FROM pages ORDER BY path")
    return [Summary(**row) for row in rows]


@router.get("/pages/{page_id}", summary="Прочитать страницу", responses=missing)
def page(page_id: int, db: DB) -> Page:
    row = db.execute("SELECT * FROM pages WHERE id = ?", (page_id,)).fetchone()
    if row is None:
        raise HTTPException(404, "Страница не найдена")
    return Page(**row, html=render(row["markdown"]))


@router.post("/pages", status_code=201, summary="Создать страницу", responses=conflict)
def create(data: PageInput, db: DB) -> Page:
    try:
        cursor = db.execute(
            "INSERT INTO pages(path, title, markdown) VALUES (?, ?, ?)",
            (data.path, data.title, data.markdown),
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "Этот путь уже занят") from exc
    return page(cursor.lastrowid, db)


@router.put(
    "/pages/{page_id}", summary="Заменить страницу", responses=missing | conflict
)
def update(page_id: int, data: PageInput, db: DB) -> Page:
    try:
        db.execute(
            """UPDATE pages SET path=?, title=?, markdown=?, updated=CURRENT_TIMESTAMP
               WHERE id=?""",
            (data.path, data.title, data.markdown, page_id),
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "Этот путь уже занят") from exc
    return page(page_id, db)


@router.delete(
    "/pages/{page_id}", status_code=204, summary="Удалить страницу", responses=missing
)
def delete(page_id: int, db: DB):
    if not db.execute("DELETE FROM pages WHERE id=?", (page_id,)).rowcount:
        raise HTTPException(404, "Страница не найдена")
