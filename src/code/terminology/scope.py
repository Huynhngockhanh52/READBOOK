"""Phạm vi của Terminology, đọc library.db ở chế độ chỉ đọc: cây lĩnh vực (kèm số cuốn), các cuốn của một lĩnh vực
(lĩnh vực đó và mọi nhánh con), và file sách trong BOOKS/."""
from __future__ import annotations

import sqlite3
from contextlib import closing
from pathlib import Path


def readOnly(db_path: Path) -> sqlite3.Connection:
    con = sqlite3.connect(f"file:{Path(db_path).as_posix()}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    return con


def descendants(rows: list[sqlite3.Row], root: int) -> set[int]:
    kids: dict[int, list[int]] = {}
    for r in rows:
        kids.setdefault(r["parent_id"], []).append(r["id"])
    out, todo = {root}, [root]
    while todo:
        for k in kids.get(todo.pop(), []):
            if k not in out:
                out.add(k)
                todo.append(k)
    return out


def fieldTree(db_path: Path) -> list[dict]:
    with closing(readOnly(db_path)) as con:
        rows = con.execute("SELECT id, name, depth, parent_id FROM fields ORDER BY depth, sort, id").fetchall()
        links = con.execute("SELECT book_id, field_id FROM book_fields").fetchall()
    out = []
    for r in rows:
        under = descendants(rows, r["id"])
        n = len({x["book_id"] for x in links if x["field_id"] in under})
        out.append({"id": r["id"], "name": r["name"], "depth": r["depth"], "parent": r["parent_id"], "books": n})
    return out


def booksOf(db_path: Path, field: int | None) -> list[dict]:
    with closing(readOnly(db_path)) as con:
        if field is None:
            ids = [r[0] for r in con.execute("SELECT id FROM books")]
        else:
            rows = con.execute("SELECT id, parent_id FROM fields").fetchall()
            under = descendants(rows, field)
            marks = ",".join("?" * len(under))
            ids = [r[0] for r in con.execute(
                f"SELECT DISTINCT book_id FROM book_fields WHERE field_id IN ({marks})", sorted(under))]
        out = []
        for bid in ids:
            b = con.execute("SELECT stem, title FROM books WHERE id = ?", (bid,)).fetchone()
            files = {r["format"]: r["filename"] for r in con.execute(
                "SELECT format, filename FROM files WHERE book_id = ? ORDER BY id", (bid,))}
            out.append({"stem": b["stem"], "title": b["title"], "files": files})
    return sorted(out, key=lambda b: b["stem"].lower())


def bookFile(sources_dir: Path, files: dict) -> Path | None:
    """PDF trước, rồi EPUB; tìm ngay trong BOOKS/ rồi mới tìm trong các thư mục con."""
    for fmt in ("pdf", "epub"):
        name = files.get(fmt)
        if not name:
            continue
        direct = Path(sources_dir) / name
        if direct.is_file():
            return direct
        hit = next((p for p in Path(sources_dir).rglob(name) if p.is_file()), None)
        if hit:
            return hit
    return None
