"""Accounts: one admin with full rights, everybody else registers as a read-only viewer. Class accounts (made by the
admin on the Account page, app/services/access.py) can be locked: no login, and their sessions stop working.

Passwords are stored as scrypt hashes with a random salt; logins are random session tokens kept in the
database and sent to the browser as an HttpOnly cookie."""
from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import sqlite3
from datetime import datetime, timedelta

from app.db import transaction
from app.errors import Forbidden, InvalidInput, Unauthorized
from app.repositories import accounts as accounts_repo
from app.repositories import users as users_repo
from app.services.access import NOTHING, Access

ADMIN, VIEWER = "admin", "viewer"
SESSION_DAYS = 30
NAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
MIN_PASS = 8
SCRYPT = {"n": 2 ** 14, "r": 8, "p": 1}


def hashPass(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, dklen=32, **SCRYPT)
    return f"scrypt${SCRYPT['n']}${SCRYPT['r']}${SCRYPT['p']}${salt.hex()}${digest.hex()}"


def checkPass(password: str, stored: str) -> bool:
    try:
        _, n, r, p, salt, digest = stored.split("$")
        test = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), dklen=32)
    except (ValueError, TypeError):
        return False
    return hmac.compare_digest(test.hex(), digest)


def checkNew(name: str, password: str) -> None:
    if not NAME_RE.match(name or ""):
        raise InvalidInput("Tên đăng nhập 3–32 ký tự, chỉ gồm chữ không dấu, số và . _ -")
    if len(password or "") < MIN_PASS:
        raise InvalidInput(f"Mật khẩu cần ít nhất {MIN_PASS} ký tự")


def register(con: sqlite3.Connection, name: str, password: str) -> sqlite3.Row:
    """New accounts are always viewers; the admin account is created only from the command line."""
    checkNew(name, password)
    if users_repo.findUser(con, name):
        raise InvalidInput("Tên đăng nhập này đã có người dùng")
    with transaction(con):
        users_repo.addUser(con, name, hashPass(password), VIEWER)
    return users_repo.findUser(con, name)


def setAdmin(con: sqlite3.Connection, name: str, password: str) -> None:
    """Create the admin account, or reset its password. There can only ever be one admin."""
    checkNew(name, password)
    admin = users_repo.adminUser(con)
    with transaction(con):
        if admin is None:
            if users_repo.findUser(con, name):
                raise InvalidInput(f"'{name}' đang là tài khoản viewer, hãy chọn tên khác cho admin")
            users_repo.addUser(con, name, hashPass(password), ADMIN)
        elif admin["username"].lower() == name.lower():
            users_repo.setPassword(con, admin["id"], hashPass(password))
        else:
            raise InvalidInput(f"Đã có admin là '{admin['username']}'; chỉ được có một admin")


def login(con: sqlite3.Connection, name: str, password: str) -> tuple[str, sqlite3.Row]:
    user = users_repo.findUser(con, name or "")
    if user is None or not checkPass(password or "", user["pw_hash"]):
        raise Unauthorized("Sai tên đăng nhập hoặc mật khẩu")
    acc = accounts_repo.accountOf(con, user["id"])
    if acc is not None and acc["locked"]:
        raise Unauthorized("Tài khoản này đang bị khoá")
    token = secrets.token_urlsafe(32)
    expires = (datetime.now() + timedelta(days=SESSION_DAYS)).strftime("%Y-%m-%d %H:%M:%S")
    with transaction(con):
        users_repo.purgeSessions(con)
        users_repo.addSession(con, token, user["id"], expires)
    return token, user


def logout(con: sqlite3.Connection, token: str | None) -> None:
    if token:
        with transaction(con):
            users_repo.dropSession(con, token)


def userFrom(con: sqlite3.Connection, token: str | None) -> sqlite3.Row:
    user = users_repo.sessionUser(con, token) if token else None
    if user is None:
        raise Unauthorized("Hãy đăng nhập")
    return user


def needAdmin(user: sqlite3.Row) -> None:
    if user["role"] != ADMIN:
        raise Forbidden("Chỉ tài khoản admin được làm việc này")


def publicUser(user: sqlite3.Row, acc: Access | None = None) -> dict:
    """What the web needs to know: the kind of account and what it may see (from access.accessOf)."""
    acc = acc or NOTHING
    kind = "admin" if user["role"] == ADMIN else "class" if acc.is_class else "viewer"
    return {"username": user["username"], "role": user["role"], "kind": kind,
            "learn": acc.learn, "lecture": acc.lecture, "pptx": acc.pptx}
