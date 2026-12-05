"""Table of contents and page count of each book, read once from the PDF/EPUB outline."""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import Callable

import pymupdf as fitz  # PyMuPDF

from app.config import Settings
from app.db import transaction
from management.repositories import books as books_repo

fitz.TOOLS.mupdf_display_errors(False)
MAX_LEVEL = 3          # chapters, sections, sub-sections
MAX_ITEMS = 400
# front/back matter that is not part of what the book teaches
SKIP = re.compile(r"^(cover|title( page)?|half title|copyright|dedication|epigraph|(brief )?contents( in detail| at a glance)?|"
                  r"table of contents|praise for.*|about (the )?(authors?|technical reviewers?|reviewers?|this book|the cover.*)|"
                  r"acknowledg(e)?ments?|foreword.*|index|colophon|also by.*|other books.*|errata|"
                  r"(o.reilly|manning|packt|no starch) .*|copyright page)$", re.I)


def readToc(path: Path) -> tuple[list[list], int | None]:
    """([[level, title, page], ...], page count) of one file; empty list when it has no outline."""
    with fitz.open(path) as doc:                      # closed at once: Windows locks an open file
        outline, count = doc.get_toc(simple=True), doc.page_count
    items = []
    for lvl, title, page in outline:
        text = re.sub(r"\s+", " ", title or "").strip()
        if lvl <= MAX_LEVEL and text and not SKIP.match(text):
            items.append([lvl, text[:160], page if page and page > 0 else None])
    return items[:MAX_ITEMS], count


def fillToc(con: sqlite3.Connection, settings: Settings, log: Callable[[str], None] = lambda _: None) -> int:
    """Read the table of contents of every book that has none stored yet. The PDF is preferred
    (its page numbers match the printed book); EPUB page counts depend on layout, so they are approximate."""
    todo = books_repo.needToc(con)
    for i, book in enumerate(todo, start=1):
        if i == 1 or i % 50 == 0 or i == len(todo):
            log(f"Đang đọc mục lục {i}/{len(todo)}…")
        toc: list = []
        files = sorted(books_repo.files_of(con, book["id"]), key=lambda f: f["format"] != "pdf")
        with transaction(con):
            for f in files:
                try:
                    items, pages = readToc(settings.sources_dir / f["filename"])
                except Exception:
                    continue
                if f["pages"] is None and pages:
                    books_repo.setPages(con, f["id"], pages)
                if not toc and items:
                    toc = items
            books_repo.update(con, book["id"], toc=json.dumps(toc, ensure_ascii=False))
    return len(todo)
