"""Trang Account: tạo tài khoản lớp, bật/tắt quyền, khoá, đổi mật khẩu, xoá, cấp chương. Chỉ admin gọi (account/api.py).

Tài khoản lớp = users.role 'viewer' + một dòng accounts (is_sv = 1). Khoá, đổi mật khẩu, xoá đều xoá mọi phiên của
tài khoản đó, nên các máy đang vào bị đăng xuất ngay ở request sau. Chương cấp được kiểm tra với book.toml; quyền cũ
của cuốn hay chương không còn thì không được đếm và mất ở lần lưu sau. Không ghi file nào trong data/."""
from __future__ import annotations

import sqlite3
from typing import Any

from app.db import transaction
from app.errors import InvalidInput, NotFound
from app.repositories import accounts
from app.repositories import users as users_repo
from app.services import auth
from translate.status import bookFrom
from translate.workspace import bookIdOf, listBooks, readBook
from utils.config import ConfigError


def catalog(settings: Any) -> list[dict[str, Any]]:
    """Mọi cuốn trong data/ và các chương: đã có bản đọc (done/ hay docx/) chưa, đã có slide (PDF) chưa."""
    out = []
    for folder in listBooks(settings.translate_dir):
        year, title = bookIdOf(folder)
        try:
            cfg = readBook(folder)
        except ConfigError:                             # book.toml sửa tay bị sai: không cấp được, bỏ qua
            continue
        book = bookFrom(folder, cfg)
        names = {c.key: c.title for c in cfg.chapters}
        out.append({"year": year, "title": title, "chapters": [
            {"key": k, "title": names.get(k, ""), "read": book.donePath(k).is_file() or book.docxPath(k).is_file(),
             "slide": book.pdfPath(k).is_file()} for k in book.keys]})
    return out


def existing(settings: Any) -> set[tuple[str, str, str]]:
    return {(b["year"], b["title"], c["key"]) for b in catalog(settings) for c in b["chapters"]}


def rowOf(con: sqlite3.Connection, user: sqlite3.Row, exist: set) -> dict[str, Any]:
    acc = accounts.accountOf(con, user["id"])
    admin = user["role"] == auth.ADMIN
    kind = "admin" if admin else "class" if acc is not None and acc["is_sv"] else "viewer"
    live = [g for g in accounts.grantsOf(con, user["id"]) if g in exist] if kind == "class" else []

    def flag(name: str) -> bool:
        return bool(acc[name]) if kind == "class" else admin

    return {"id": user["id"], "username": user["username"], "kind": kind, "created_at": user["created_at"],
            "learn": flag("is_learn"), "lecture": flag("is_lecture"), "pptx": flag("can_pptx"),
            "locked": bool(acc["locked"]) if kind == "class" else False,
            "books": len({g[:2] for g in live}), "chapters": len(live)}


def listAll(con: sqlite3.Connection, settings: Any) -> list[dict[str, Any]]:
    exist = existing(settings)
    return [rowOf(con, u, exist) for u in accounts.listAccounts(con)]


def userOf(con: sqlite3.Connection, user_id: int) -> sqlite3.Row:
    user = con.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        raise NotFound("Không có tài khoản này")
    if user["role"] == auth.ADMIN:
        raise InvalidInput("Tài khoản admin không sửa ở trang này (đổi mật khẩu admin bằng dòng lệnh)")
    return user


def classOf(con: sqlite3.Connection, user_id: int) -> sqlite3.Row:
    user = userOf(con, user_id)
    acc = accounts.accountOf(con, user_id)
    if acc is None or not acc["is_sv"]:
        raise InvalidInput("Đây là viewer tự đăng ký, không phải tài khoản lớp")
    return user


def create(con: sqlite3.Connection, settings: Any, name: str, password: str) -> dict[str, Any]:
    auth.checkNew(name, password)
    if users_repo.findUser(con, name):
        raise InvalidInput("Tên đăng nhập này đã có người dùng")
    with transaction(con):
        user_id = users_repo.addUser(con, name, auth.hashPass(password), auth.VIEWER)
        accounts.addAccount(con, user_id)
    return rowOf(con, users_repo.findUser(con, name), existing(settings))


def patch(con: sqlite3.Connection, settings: Any, user_id: int, flags: dict[str, bool]) -> dict[str, Any]:
    user = classOf(con, user_id)
    with transaction(con):
        accounts.setFlags(con, user_id, flags)
        if flags.get("locked"):
            accounts.dropSessions(con, user_id)
    return rowOf(con, user, existing(settings))


def setPassword(con: sqlite3.Connection, user_id: int, password: str) -> None:
    user = classOf(con, user_id)
    auth.checkNew(user["username"], password)
    with transaction(con):
        users_repo.setPassword(con, user_id, auth.hashPass(password))
        accounts.dropSessions(con, user_id)


def delete(con: sqlite3.Connection, user_id: int) -> None:
    userOf(con, user_id)
    with transaction(con):
        con.execute("DELETE FROM users WHERE id = ?", (user_id,))   # cascade: sessions, accounts, account_chapters


def grantsOf(con: sqlite3.Connection, settings: Any, user_id: int) -> dict[str, Any]:
    """The chapters granted that still exist: a grant on a renamed folder or a removed chapter is never offered back
    (the dialog sends this list again on "Lưu"; setGrants would refuse it)."""
    classOf(con, user_id)
    exist = existing(settings)
    return {"chapters": [{"year": y, "title": t, "key": k} for y, t, k in accounts.grantsOf(con, user_id)
                         if (y, t, k) in exist]}


def setGrants(con: sqlite3.Connection, settings: Any, user_id: int, chapters: list[dict[str, str]]) -> dict[str, Any]:
    classOf(con, user_id)
    exist = existing(settings)
    rows = list(dict.fromkeys((c["year"], c["title"], c["key"]) for c in chapters))
    bad = [r for r in rows if r not in exist]
    if bad:
        year, title, key = bad[0]
        raise InvalidInput(f"Không có chương {key} trong {title} ({year})")
    with transaction(con):
        accounts.setGrants(con, user_id, rows)
    return grantsOf(con, settings, user_id)
