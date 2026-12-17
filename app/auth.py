import hashlib
import os
import secrets
import sqlite3
import time
from typing import Annotated, Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerificationError
from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.security import APIKeyCookie
from pydantic import BaseModel, Field, SecretStr, ValidationError

from .db import DB, connection

hasher = PasswordHasher()
cookie = APIKeyCookie(name="session", auto_error=False)
Token = Annotated[str | None, Depends(cookie)]
lifetime = 8 * 60 * 60
auth_errors = {
    401: {"description": "Нужен вход в систему"},
    403: {"description": "Недостаточно прав"},
}
router = APIRouter(prefix="/api", tags=["Доступ"], responses=auth_errors)


class User(BaseModel):
    username: str
    role: Literal["admin", "editor", "reader"]


class Credentials(BaseModel):
    username: str = Field(pattern=r"^[a-zA-Z0-9._-]{1,48}$")
    password: SecretStr = Field(min_length=12, max_length=128)


class NewUser(Credentials):
    role: Literal["editor", "reader"]


def insert_user(db: DB, data: Credentials, role: str):
    password_hash = hasher.hash(data.password.get_secret_value())
    try:
        db.execute(
            "INSERT INTO users(username, password_hash, role) VALUES (?, ?, ?)",
            (data.username, password_hash, role),
        )
    except sqlite3.IntegrityError as exc:
        raise HTTPException(409, "Логин уже занят") from exc


def bootstrap():
    with connection() as db:
        if db.execute("SELECT 1 FROM users WHERE role='admin'").fetchone():
            return
        try:
            data = Credentials(
                username=os.getenv("ADMIN_USERNAME", "admin"),
                password=os.getenv("ADMIN_PASSWORD", ""),
            )
        except ValidationError:
            raise RuntimeError("Проверьте ADMIN_USERNAME и ADMIN_PASSWORD") from None
        insert_user(db, data, "admin")


def digest(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def current_user(db: DB, token: Token) -> User:
    if token:
        row = db.execute(
            """SELECT username, role FROM users JOIN sessions ON users.id=sessions.user_id
               WHERE token_hash=? AND expires>?""",
            (digest(token), time.time()),
        ).fetchone()
        if row:
            return User(**row)
    raise HTTPException(401, "Войдите в систему")


Account = Annotated[User, Depends(current_user)]


def require_editor(user: Account) -> User:
    if user.role not in {"editor", "admin"}:
        raise HTTPException(403, "Недостаточно прав")
    return user


def require_admin(user: Account) -> User:
    if user.role != "admin":
        raise HTTPException(403, "Требуются права администратора")
    return user


Editor = Annotated[User, Depends(require_editor)]
Admin = Annotated[User, Depends(require_admin)]


@router.post("/login", summary="Войти и получить cookie сеанса")
def login(data: Credentials, response: Response, db: DB) -> User:
    row = db.execute(
        "SELECT * FROM users WHERE username=?", (data.username,)
    ).fetchone()
    if row:
        try:
            hasher.verify(row["password_hash"], data.password.get_secret_value())
        except VerificationError:
            row = None
    if not row:
        raise HTTPException(401, "Неверный логин или пароль")
    token = secrets.token_urlsafe(32)
    db.execute("DELETE FROM sessions WHERE expires<=?", (time.time(),))
    db.execute(
        "INSERT INTO sessions(token_hash, user_id, expires) VALUES (?, ?, ?)",
        (digest(token), row["id"], time.time() + lifetime),
    )
    response.set_cookie(
        "session",
        token,
        httponly=True,
        samesite="strict",
        max_age=lifetime,
        secure=os.getenv("COOKIE_SECURE") == "1",
    )
    return User(username=row["username"], role=row["role"])


@router.get("/me", summary="Получить текущего пользователя")
def me(user: Account) -> User:
    return user


@router.post("/logout", status_code=204, summary="Завершить сеанс")
def logout(response: Response, db: DB, user: Account, token: Token):
    db.execute("DELETE FROM sessions WHERE token_hash=?", (digest(token),))
    response.delete_cookie("session")


@router.post(
    "/users",
    status_code=201,
    summary="Создать читателя или редактора (admin)",
    responses={409: {"description": "Логин уже занят"}},
)
def create_user(data: NewUser, db: DB, admin: Admin) -> User:
    insert_user(db, data, data.role)
    return User(username=data.username, role=data.role)
