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
            CREATE TABLE IF NOT EXISTS pages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                path TEXT NOT NULL UNIQUE,
                title TEXT NOT NULL,
                markdown TEXT NOT NULL,
                updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            );
        """)
