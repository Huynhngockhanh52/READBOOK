"""Renaming one book (`python -m app rename-book <id|stem> "<new stem>"`): the files in BOOKS/, then in one step the
database (stem, title, year, marker, file names) and every file that names the book — the summary
(data/management/summaries), the table of contents (data/management/toc), the learning paths (data/management/paths),
and Terminology's notebook, Index, snapshot and study pages (data/terminology). A rescan then finds nothing new.

The book files go first (the likeliest to fail, e.g. a PDF open in a reader); if anything after fails, they are
renamed back and the database is rolled back. Text files are staged (services/filestage.py) and put in place after
the commit. Translation folders (data/<year>/<title>/) are the user's own and are only reported, never renamed.
"""
from __future__ import annotations

import os
import re
import sqlite3
from datetime import datetime
from pathlib import Path

from app.config import Settings
from app.db import transaction
from app.errors import InvalidInput
from management.repositories import books as books_repo
from management.services import summary, tocedit
from management.services.filestage import Stage, stageFile
from management.services.naming import parse_stem
from terminology.db import openDb
from terminology.paths import TermPaths


def checkStem(con: sqlite3.Connection, stem: str) -> str:
    stem = stem.strip()
    if not stem or any(c in stem for c in '/\\:*?"<>|') or ".." in stem:
        raise InvalidInput(f"Tên sách không hợp lệ: {stem!r}")
    if parse_stem(stem).year is None:
        raise InvalidInput("Tên sách cần có năm, ví dụ “Tên sách (2026)”")
    if books_repo.find_by_stem(con, stem):
        raise InvalidInput(f"Đã có cuốn tên “{stem}”")
    return stem


def bookFiles(settings: Settings, names: list[str]) -> list[Path]:
    out = []
    for name in names:
        direct = settings.sources_dir / name
        hit = direct if direct.is_file() else next((p for p in settings.sources_dir.rglob(name) if p.is_file()), None)
        if hit is None:
            raise InvalidInput(f"Không thấy file {name} trong {settings.sources_dir}")
        out.append(hit)
    return out


def renameBook(con: sqlite3.Connection, settings: Settings, book_id: int, new_stem: str) -> dict:
    book = books_repo.get_for_api(con, book_id)
    if book is None:
        raise InvalidInput(f"Không có cuốn id {book_id}")
    old, new = book["stem"], checkStem(con, new_stem)
    name = parse_stem(new)
    old_title, new_title = book["title"], name.title
    files = bookFiles(settings, [f["filename"] for f in book["files"]])
    moved: list[tuple[Path, Path]] = []
    stage = Stage()
    try:
        for f in files:                                   # 1. the book files (undone below if anything fails)
            target = f.with_name(new + f.suffix)
            if target.exists():
                raise InvalidInput(f"Đã có file {target.name}")
            os.rename(f, target)
            moved.append((f, target))
        with transaction(con):                            # 2. database + staged text files
            con.execute("UPDATE books SET stem = ?, title = ?, year = ?, marker = ? WHERE id = ?",
                        (new, new_title, name.year, name.marker, book_id))
            for src, dst in moved:
                con.execute("UPDATE files SET filename = ? WHERE book_id = ? AND filename = ?", (dst.name, book_id, src.name))
            _summary(con, settings, book_id, old, new, stage)
            _move(tocedit.tocFile(settings, old), tocedit.tocFile(settings, new), [(f"book_id: {old}", f"book_id: {new}")], stage)
            for path in sorted((settings.data_dir / "paths").rglob("*.md")) if (settings.data_dir / "paths").is_dir() else []:
                _edit(path, [(old, new)], stage, lines_only=True)
            terms = _terminology(settings, old, new, old_title, new_title, stage)
    except BaseException:
        stage.drop()
        for src, dst in reversed(moved):
            os.rename(dst, src)
        raise
    problems = stage.finish()
    _termDb(settings, old, new)
    _log(settings, f"{old} → {new}")
    folder = settings.data_dir / str(book["year"] or "unknown") / old_title
    return {"files": len(moved), "texts": len(stage.writes), "terms": terms, "problems": problems,
            "translate_folder": str(folder) if folder.is_dir() else None}


def _summary(con: sqlite3.Connection, settings: Settings, book_id: int, old: str, new: str, stage: Stage) -> None:
    src = summary.mdPath(settings, old)
    if not src.is_file():
        return
    text = src.read_text(encoding="utf-8").replace(f"\nstem: {old}\n", f"\nstem: {new}\n", 1).replace(f"\n# {old}\n", f"\n# {new}\n", 1)
    if text.startswith(f"---\nstem: {old}\n"):
        text = text.replace(f"---\nstem: {old}\n", f"---\nstem: {new}\n", 1)
    target = summary.mdPath(settings, new)
    stage.writes.append((stageFile(target, text), target))
    stage.removes.append(src)
    con.execute("UPDATE books SET meta_hash = ? WHERE id = ?", (summary.textHash(text), book_id))


def _move(src: Path, dst: Path, swaps: list[tuple[str, str]], stage: Stage) -> None:
    if not src.is_file():
        return
    text = src.read_text(encoding="utf-8")
    for a, b in swaps:
        text = text.replace(a, b)
    stage.writes.append((stageFile(dst, text), dst))
    stage.removes.append(src)


def _edit(path: Path, swaps: list[tuple[str, str]], stage: Stage, lines_only: bool = False) -> bool:
    """Stage `path` with the swaps made; with lines_only an old stem is only replaced as a whole name on a list line."""
    text = path.read_text(encoding="utf-8")
    new = text
    for a, b in swaps:
        if lines_only:
            new = re.sub(rf"(?m)(^[-*]\s*(?:\[[^\]]*\]\s*)?|->\s+){re.escape(a)}(?=\s*(?:->|:|$))", lambda m: m.group(1) + b, new)
        else:
            new = new.replace(a, b)
    if new == text:
        return False
    stage.writes.append((stageFile(path, new), path))
    return True


def _terminology(settings: Settings, old: str, new: str, old_title: str, new_title: str, stage: Stage) -> int:
    p = TermPaths(settings.term_dir)
    _move(p.notes / f"{old}.md", p.notes / f"{new}.md", [(f"book_id: {old}", f"book_id: {new}")], stage)
    _move(p.index / f"{old}.json", p.index / f"{new}.json", [], stage)
    _move(p.index / f"{old}.txt", p.index / f"{new}.txt", [], stage)
    _move(p.snaps / f"{old}.json", p.snaps / f"{new}.json", [], stage)
    pages = 0
    if p.terms.is_dir() and old_title != new_title:
        for f in sorted(p.terms.glob("*.md")):
            pages += _edit(f, [(f"**{old_title}**", f"**{new_title}**")], stage)
    return pages


def _termDb(settings: Settings, old: str, new: str) -> None:
    db = TermPaths(settings.term_dir).db_file
    if not db.is_file():
        return
    con = openDb(db)
    try:
        with con:
            con.execute("UPDATE mentions SET book = ? WHERE book = ?", (new, old))
            con.execute("UPDATE notebooks SET book = ? WHERE book = ?", (new, old))
    finally:
        con.close()


def _log(settings: Settings, line: str) -> None:
    now = datetime.now()
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    with (settings.logs_dir / f"rename-{now:%Y-%m}.log").open("a", encoding="utf-8") as f:
        f.write(f"{now:%Y-%m-%d %H:%M:%S} {line}\n")
