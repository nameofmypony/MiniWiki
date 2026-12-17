import os
import sqlite3
from collections.abc import Iterator
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Annotated

from fastapi import Depends


@contextmanager
def connection() -> Iterator[sqlite3.Connection]:
    path = Path(os.getenv("DATABASE_PATH", "data/wiki.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, check_same_thread=False)) as db:
        db.row_factory = sqlite3.Row
        db.create_function("fold", 1, str.casefold, deterministic=True)
        db.execute("PRAGMA foreign_keys = ON")
        with db:
            yield db


def database() -> Iterator[sqlite3.Connection]:
    with connection() as db:
        yield db


DB = Annotated[sqlite3.Connection, Depends(database)]


def initialize():
    with connection() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL CHECK(role IN ('admin', 'editor', 'reader'))
            );
            CREATE TABLE IF NOT EXISTS sessions (
                token_hash TEXT PRIMARY KEY,
                user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                expires REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS pages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                markdown TEXT NOT NULL,
                updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
            CREATE TABLE IF NOT EXISTS page_tags (
                page_id INTEGER REFERENCES pages(id) ON DELETE CASCADE,
                tag TEXT NOT NULL,
                PRIMARY KEY (page_id, tag)
            );
            CREATE VIEW IF NOT EXISTS wiki AS
            SELECT p.*,
              (SELECT json_group_array(tag) FROM page_tags WHERE page_id=p.id) AS tags,
              EXISTS (SELECT 1 FROM page_tags WHERE page_id=p.id AND tag='public')
                AS is_public
            FROM pages p;
        """)
