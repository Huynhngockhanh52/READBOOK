"""Đồng bộ sổ tay (notes/<stem>.md) vào terminology.db, ghi nhật ký mọi thay đổi.

Mỗi sổ đổi (sha1 khác) hoặc được chỉ định: điền key trống (ghi lại file), đọc, so với bản đã biết
(db/snap/<stem>.json — có cả definition, thứ không bao giờ vào bảng DB), ghi nhật ký, rồi thay các dòng
mentions(source='note') của cuốn đó và cập nhật terms. Sổ bị xoá khỏi đĩa: bỏ các dòng của nó.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from datetime import datetime
from pathlib import Path

from terminology.changelog import logChange
from terminology.keys import normKey
from terminology.notes import fillKeys, parseNotes
from terminology.paths import TermPaths, readText, writeAtomic

SNAP_FIELDS = ("name", "chapter", "page", "category", "status", "definition")


def noteStem(path: Path) -> str:
    return Path(path).stem


def sha1(text: str) -> str:
    return hashlib.sha1(text.encode("utf-8")).hexdigest()


def short(text: str, size: int = 200) -> str:
    text = str(text).replace("\n", " ")
    return text if len(text) <= size else text[: size - 1] + "…"


def readSnap(paths: TermPaths, stem: str) -> dict:
    f = paths.snaps / f"{stem}.json"
    try:
        return json.loads(f.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def logDiff(paths: TermPaths, stem: str, old: dict, new: dict) -> None:
    gone = [k for k in old if k not in new]
    came = [k for k in new if k not in old]
    for k in list(gone):                                   # removed + added, same chapter and page: a rename
        o = old[k]
        mate = next((n for n in came if new[n]["chapter"] == o["chapter"] and new[n]["page"] == o["page"]
                     and o["page"] is not None), None)
        if mate:
            gone.remove(k)
            came.remove(mate)
            logChange(paths, "notes", stem, o["chapter"], f"{o['name']} [{k}] → {new[mate]['name']} [{mate}]", "ĐỔI TÊN?")
    for k in came:
        logChange(paths, "notes", stem, new[k]["chapter"], f"{new[k]['name']} [{k}]", "THÊM MỤC")
    for k in gone:
        o = old[k]
        logChange(paths, "notes", stem, o["chapter"], f"{o['name']} [{k}]",
                  f'XOÁ MỤC (definition cũ: "{short(o.get("definition", ""), 2000)}")')
    for k in new:
        if k not in old:
            continue
        for f in SNAP_FIELDS:
            a, b = old[k].get(f), new[k].get(f)
            if a != b:
                logChange(paths, "notes", stem, new[k]["chapter"], f"{new[k]['name']} [{k}]",
                          f"{f}: {short(a if a is not None else '')} → {short(b if b is not None else '')}")


def syncOne(paths: TermPaths, con: sqlite3.Connection, f: Path) -> None:
    stem = noteStem(f)
    text = readText(f)
    filled, added = fillKeys(text)
    if added:
        if readText(f) != text:                           # edited again while we read: leave it for the next round
            raise ValueError("file sổ tay vừa đổi trong lúc đọc, đồng bộ lại sau")
        writeAtomic(f, filled)
        text = filled
    nb = parseNotes(text)
    new = {e.key: {"name": e.name, "chapter": e.chapter, "page": e.page, "category": e.category,
                   "status": e.status, "definition": e.definition} for e in nb.entries}
    logDiff(paths, stem, readSnap(paths, stem), new)
    for k in nb.dups:
        logChange(paths, "notes", stem, "", f"[{k}]", "TRÙNG KEY (giữ mục đầu)")
    merged = {r["alias"]: r["key"] for r in con.execute("SELECT alias, key FROM aliases")}
    own = [e for e in nb.entries if merged.get(normKey(e.name), e.key) == e.key]
    gone = [e for e in nb.entries if merged.get(normKey(e.name), e.key) != e.key]    # gộp vào thuật ngữ khác
    con.execute("DELETE FROM mentions WHERE book = ? AND source = 'note'", (stem,))
    con.executemany("INSERT INTO mentions (key, book, chapter, page, source, parent, status) VALUES (?, ?, ?, ?, 'note', NULL, ?)",
                    [(merged.get(normKey(e.name), e.key), stem, e.chapter, e.page, e.status) for e in nb.entries])
    con.executemany(
        "INSERT INTO terms (key, name, category) VALUES (?, ?, NULLIF(?, '')) ON CONFLICT(key) DO UPDATE SET "
        "name = excluded.name, category = excluded.category",
        [(e.key, e.name, e.category) for e in own])
    con.executemany("INSERT OR IGNORE INTO terms (key, name) VALUES (?, ?)", [(merged[normKey(e.name)], e.name) for e in gone])
    writeAtomic(paths.snaps / f"{stem}.json", json.dumps(new, ensure_ascii=False, indent=1))
    con.execute("INSERT INTO notebooks (book, hash, synced_at) VALUES (?, ?, ?) ON CONFLICT(book) DO UPDATE SET "
                "hash = excluded.hash, synced_at = excluded.synced_at",
                (stem, sha1(text), datetime.now().isoformat(timespec="seconds")))
    con.commit()


def syncNotes(paths: TermPaths, con: sqlite3.Connection, only: list[str] | None = None) -> dict:
    paths.make()
    known = {r["book"]: r["hash"] for r in con.execute("SELECT book, hash FROM notebooks")}
    files = {noteStem(f): f for f in sorted(paths.notes.glob("*.md"))}
    changed, errors = [], []
    for stem, f in files.items():
        if only is not None and stem not in only:
            continue
        try:
            if only is None and known.get(stem) == sha1(readText(f)):
                continue
            syncOne(paths, con, f)
            changed.append(stem)
        except (OSError, ValueError, sqlite3.Error) as exc:
            con.rollback()
            errors.append(f"{stem}: {exc}")
    for stem in known:
        if stem not in files and (only is None or stem in only):
            logDiff(paths, stem, readSnap(paths, stem), {})    # every entry, with its definition, stays in the log
            con.execute("DELETE FROM mentions WHERE book = ? AND source = 'note'", (stem,))
            con.execute("DELETE FROM notebooks WHERE book = ?", (stem,))
            con.commit()
            (paths.snaps / f"{stem}.json").unlink(missing_ok=True)
            logChange(paths, "notes", stem, "XOÁ SỔ (file sổ tay không còn)")
    return {"changed": changed, "errors": errors}
