"""Keep the database in step with the sources folder.

New files become books (the PDF and EPUB of one title share a book), files that disappeared are
dropped, and every book without a cover gets one."""
from __future__ import annotations

import sqlite3
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Callable

import pymupdf as fitz  # PyMuPDF

from app.config import FORMATS, Settings
from app.db import transaction
from management.repositories import books as books_repo
from management.services.covers import make_cover
from management.services.naming import parse_stem
from management.services.origins import load_origins

fitz.TOOLS.mupdf_display_errors(False)
TEXT_CHECK_PAGES = 12
MIN_TEXT_CHARS = 500


@dataclass
class SyncReport:
    added: int = 0
    removed: int = 0
    covers: int = 0
    books: int = 0
    warning: str | None = None

    def as_dict(self) -> dict:
        return asdict(self)


def sync(con: sqlite3.Connection, settings: Settings, log: Callable[[str], None] = lambda _: None) -> SyncReport:
    report = SyncReport()
    on_disk = _book_files(settings.sources_dir)
    known = books_repo.all_files(con)
    origins = load_origins(settings.logs_dir, settings.log_root) if settings.log_root else {}

    # Safety net: a missing or empty book folder (not copied yet, drive not plugged in, wrong path in
    # settings.toml) must not wipe the library. Books are only dropped when at least one file is still there.
    may_remove = bool(on_disk)
    if not may_remove and known:
        report.warning = (f"Thư mục sách {settings.sources_dir} không có hoặc đang trống nên chưa xoá gì khỏi thư viện. "
                          "Copy sách vào rồi bấm Quét lại.")
        log(report.warning)

    with transaction(con):
        for key, row in known.items():
            if may_remove and key not in on_disk:
                books_repo.delete_file(con, row["id"])
                report.removed += 1

        for key, path in sorted(on_disk.items()):
            if key in known:
                continue
            _add_file(con, path, origins.get(key))
            report.added += 1
        books_repo.refresh_missing(con)

    if report.added or report.removed:
        log(f"Sách: +{report.added} file mới, -{report.removed} file không còn")
    report.covers = _ensure_covers(con, settings, log)
    report.books = con.execute("SELECT COUNT(*) FROM books WHERE missing = 0").fetchone()[0]
    return report


def _book_files(folder: Path) -> dict[str, Path]:
    if not folder.is_dir():
        return {}
    return {p.name.lower(): p for p in folder.iterdir()
            if p.is_file() and p.suffix.lower().lstrip(".") in FORMATS}


def _add_file(con: sqlite3.Connection, path: Path, origin: str | None) -> None:
    stem, fmt = path.stem, path.suffix.lower().lstrip(".")
    book = books_repo.find_by_stem(con, stem)
    if book is None:
        name = parse_stem(stem)
        book_id = books_repo.create(con, stem, name.title, name.year, name.marker, origin)
    else:
        book_id = book["id"]
        if book["origin"] is None and origin is not None:
            books_repo.update(con, book_id, origin=origin)
        books_repo.update(con, book_id, cover=None, toc=None)   # a new format may give a better cover / TOC
    pages, has_text = _pdf_info(path) if fmt == "pdf" else (None, None)
    books_repo.add_file(con, book_id, path.name, fmt, path.stat().st_size, pages, has_text)


def _pdf_info(path: Path) -> tuple[int | None, bool | None]:
    try:
        with fitz.open(path) as doc:                  # closed at once: Windows locks an open file
            if doc.needs_pass:
                return doc.page_count, None
            chars = sum(len(doc[i].get_text()) for i in range(min(TEXT_CHECK_PAGES, doc.page_count)))
            return doc.page_count, chars >= MIN_TEXT_CHARS
    except Exception:
        return None, None


def _ensure_covers(con: sqlite3.Connection, settings: Settings, log: Callable[[str], None]) -> int:
    todo = [b for b in books_repo.active_covers(con)
            if b["cover"] != "" and not (b["cover"] and (settings.covers_dir / b["cover"]).exists())]
    made = 0
    for i, book in enumerate(todo, start=1):
        if i == 1 or i % 25 == 0 or i == len(todo):
            log(f"Đang tạo bìa {i}/{len(todo)}…")
        files = [(f["format"], settings.sources_dir / f["filename"]) for f in books_repo.files_of(con, book["id"])]
        name = f"{book['id']}.jpg"
        ok = make_cover(files, settings.covers_dir / name)
        with transaction(con):
            books_repo.update(con, book["id"], cover=name if ok else "")
        made += ok
    return made
