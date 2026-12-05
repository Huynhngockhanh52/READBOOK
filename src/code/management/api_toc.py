"""Mục lục duyệt được (management/services/tocedit.py) over HTTP, admin only: /api/admin/toc*."""
from __future__ import annotations

import json
import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from app.api.deps import get_con, get_settings, needAdmin
from app.config import Settings
from app.errors import NotFound
from management.services import tocedit

router = APIRouter(prefix="/api/admin/toc", dependencies=[Depends(needAdmin)])


class TocItem(BaseModel):
    level: int = Field(ge=1, le=tocedit.MAX_LEVEL)
    kind: str
    title: str = Field(min_length=1, max_length=500)
    page: int | None = Field(None, ge=0)


class TocSave(BaseModel):
    items: list[TocItem] = Field(max_length=2000)
    hash: str = ""


class TocHash(BaseModel):
    hash: str = ""


def rawToc(value: str | None) -> list:
    """books.toc: [[level, title, page]] (older rows: [items, pages])."""
    data = json.loads(value) if value else []
    if data and isinstance(data[0], list) and data[0] and isinstance(data[0][0], list):
        data = data[0]
    return data


def bookRow(con: sqlite3.Connection, book_id: int) -> sqlite3.Row:
    row = con.execute("SELECT id, stem, title, toc FROM books WHERE id = ?", (book_id,)).fetchone()
    if row is None:
        raise NotFound(f"Không có sách {book_id}")
    return row


def answer(row: sqlite3.Row, body: dict) -> dict:
    return {"book_id": row["id"], "stem": row["stem"], "title": row["title"], **body}


@router.get("")
def listStates(con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)) -> list[dict]:
    rows = con.execute("SELECT id, stem, title, toc FROM books ORDER BY title COLLATE NOCASE").fetchall()
    return [{"book_id": r["id"], "stem": r["stem"], "title": r["title"], "state": tocedit.stateOf(settings, r["stem"], rawToc(r["toc"]))} for r in rows]


@router.get("/{book_id}")
def readOne(book_id: int, con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)) -> dict:
    row = bookRow(con, book_id)
    return answer(row, tocedit.readToc(settings, row["stem"], rawToc(row["toc"])))


@router.put("/{book_id}")
def saveDraft(book_id: int, body: TocSave, con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)) -> dict:
    row = bookRow(con, book_id)
    try:
        return answer(row, tocedit.saveDraft(settings, row["stem"], [i.model_dump() for i in body.items], body.hash))
    except tocedit.StaleFile as err:
        raise HTTPException(409, str(err)) from None
    except ValueError as err:
        raise HTTPException(422, str(err)) from None


@router.post("/{book_id}/autofix")
def autofix(book_id: int, con: sqlite3.Connection = Depends(get_con)) -> dict:
    row = bookRow(con, book_id)
    items = tocedit.autofix(tocedit.fromBookmarks(rawToc(row["toc"])))
    return answer(row, {"items": [i.__dict__ for i in items]})


def _approve(book_id: int, body: TocHash, con: sqlite3.Connection, settings: Settings, approved: bool) -> dict:
    row = bookRow(con, book_id)
    try:
        return answer(row, tocedit.setApproved(settings, row["stem"], body.hash, approved))
    except tocedit.StaleFile as err:
        raise HTTPException(409, str(err)) from None
    except ValueError as err:                       # nothing to approve
        raise HTTPException(422, str(err)) from None


@router.post("/{book_id}/approve")
def approve(book_id: int, body: TocHash, con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)) -> dict:
    return _approve(book_id, body, con, settings, True)


@router.post("/{book_id}/unapprove")
def unapprove(book_id: int, body: TocHash, con: sqlite3.Connection = Depends(get_con), settings: Settings = Depends(get_settings)) -> dict:
    return _approve(book_id, body, con, settings, False)
