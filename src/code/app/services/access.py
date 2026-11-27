"""Who may read which translation and view which slides: the one place every route of Translate and Slide asks.

    admin            everything
    class account    (accounts.is_sv = 1, not locked) the chapters granted to it in account_chapters: their
                     translation when is_learn, their slides when is_lecture, the PPTX too when can_pptx
    anybody else     nothing (a self-registered viewer only browses Management)

A chapter is named by the folders of its book, data/<year>/<title>/, and its key in book.toml. Grants on a book or
chapter that no longer exists simply match nothing."""
from __future__ import annotations

import re
import sqlite3
from dataclasses import dataclass, field

from app.repositories import accounts

IMG_RE = re.compile(r"^(.+)\.\d+\.(jpg|jpeg|png|gif)$", re.I)     # reader images: <chapter>.<n>.jpg (docx2md)


@dataclass(frozen=True)
class Access:
    admin: bool
    learn: bool
    lecture: bool
    pptx: bool
    grants: dict[tuple[str, str], frozenset[str]] = field(default_factory=dict)
    is_class: bool = False                                        # a class account (accounts.is_sv = 1)


NOTHING = Access(False, False, False, False, {})


def accessOf(con: sqlite3.Connection, user: sqlite3.Row | None) -> Access:
    if user is None:
        return NOTHING
    if user["role"] == "admin":
        return Access(True, True, True, True, {})
    acc = accounts.accountOf(con, user["id"])
    if acc is None or not acc["is_sv"] or acc["locked"]:
        return NOTHING
    books: dict[tuple[str, str], set[str]] = {}
    for year, title, key in accounts.grantsOf(con, user["id"]):
        books.setdefault((year, title), set()).add(key)
    return Access(False, bool(acc["is_learn"]), bool(acc["is_lecture"]), bool(acc["can_pptx"]),
                  {b: frozenset(keys) for b, keys in books.items()}, is_class=True)


def granted(acc: Access, year: str, title: str, key: str) -> bool:
    return key in acc.grants.get((year, title), ())


def canRead(acc: Access, year: str, title: str, key: str) -> bool:
    return acc.admin or (acc.learn and granted(acc, year, title, key))


def canView(acc: Access, year: str, title: str, key: str) -> bool:
    return acc.admin or (acc.lecture and granted(acc, year, title, key))


def canPptx(acc: Access, year: str, title: str, key: str) -> bool:
    return acc.admin or (acc.pptx and canView(acc, year, title, key))


def canImage(acc: Access, year: str, title: str, name: str) -> bool:
    """A reader image belongs to the chapter in its name (01.3.jpg -> "01" or "_01"); any other name: admin only."""
    if acc.admin:
        return True
    m = IMG_RE.match(name or "")
    return bool(m) and (canRead(acc, year, title, m.group(1)) or canRead(acc, year, title, "_" + m.group(1)))


def booksOf(acc: Access, lecture: bool) -> dict[tuple[str, str], frozenset[str]]:
    """The books a class account sees in Translate (lecture=False) or Slide (lecture=True), with their chapters."""
    allowed = acc.lecture if lecture else acc.learn
    return dict(acc.grants) if allowed else {}
