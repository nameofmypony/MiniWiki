import sqlite3

from fastapi import APIRouter, HTTPException

from .auth import Account, Editor, auth_errors
from .content import Draft, Page, PageInput, Summary, render
from .db import DB

router = APIRouter(prefix="/api", tags=["Страницы"], responses=auth_errors)
missing = {404: {"description": "Страница не найдена"}}
conflict = {409: {"description": "Этот путь уже занят"}}


@router.post("/preview", summary="Предпросмотр Markdown без сохранения")
def preview(data: Draft, user: Editor) -> dict[str, str]:
    return {"html": render(data.markdown)}


@router.get("/pages", summary="Поиск по заголовку, тексту и тегу")
def pages(db: DB, user: Account, q: str = "", tag: str = "") -> list[Summary]:
    """q – подстрока в заголовке или Markdown, tag – точное имя тега."""
    term = q.strip().casefold()
    label = tag.strip().casefold()
    rows = db.execute(
        """SELECT id, path, title, updated, tags FROM wiki
           WHERE (? OR is_public)
           AND (?='' OR instr(fold(title), ?) OR instr(fold(markdown), ?))
           AND (?='' OR EXISTS (
               SELECT 1 FROM page_tags WHERE page_id=wiki.id AND tag=?))
           ORDER BY path""",
        (user.role != "reader", term, term, term, label, label),
    )
    return [Summary(**row) for row in rows]


def set_tags(db: DB, page_id: int, tags: list[str]):
    db.execute("DELETE FROM page_tags WHERE page_id=?", (page_id,))
    db.executemany(
        "INSERT INTO page_tags(page_id, tag) VALUES (?, ?)",
        [(page_id, tag) for tag in tags],
    )


@router.get("/pages/{page_id}", summary="Прочитать страницу", responses=missing)
def page(page_id: int, db: DB, user: Account) -> Page:
    row = db.execute(
        "SELECT * FROM wiki WHERE id=? AND (? OR is_public)",
        (page_id, user.role != "reader"),
    ).fetchone()
    if row is None:
        raise HTTPException(404, "Страница не найдена")
    return Page(**row, html=render(row["markdown"]))


@router.post("/pages", status_code=201, summary="Создать страницу", responses=conflict)
def create(data: PageInput, db: DB, user: Editor) -> Page:
    try:
        cursor = db.execute(
            "INSERT INTO pages(path, title, markdown) VALUES (?, ?, ?)",
            (data.path, data.title, data.markdown),
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "Этот путь уже занят") from exc
    set_tags(db, cursor.lastrowid, data.tags)
    return page(cursor.lastrowid, db, user)


@router.put(
    "/pages/{page_id}", summary="Заменить страницу", responses=missing | conflict
)
def update(page_id: int, data: PageInput, db: DB, user: Editor) -> Page:
    try:
        cursor = db.execute(
            """UPDATE pages SET path=?, title=?, markdown=?, updated=CURRENT_TIMESTAMP
               WHERE id=?""",
            (data.path, data.title, data.markdown, page_id),
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "Этот путь уже занят") from exc
    if not cursor.rowcount:
        raise HTTPException(404, "Страница не найдена")
    set_tags(db, page_id, data.tags)
    return page(page_id, db, user)


@router.delete(
    "/pages/{page_id}", status_code=204, summary="Удалить страницу", responses=missing
)
def delete(page_id: int, db: DB, user: Editor):
    if not db.execute("DELETE FROM pages WHERE id=?", (page_id,)).rowcount:
        raise HTTPException(404, "Страница не найдена")
