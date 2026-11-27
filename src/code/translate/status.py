"""Trạng thái một cuốn dịch, luôn đọc lại từ file trên đĩa (chạy bằng terminal thì web cũng thấy ngay).

Mỗi chương có 5 cột: part (1 tách), text (2 trích), md (3 dịch), docx (4 tạo DOCX), done (đã duyệt).
Bản cho thẻ Đọc lấy theo thứ tự: done/ -> docx/ -> bản dịch thô md/.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from translate.workspace import BookCfg, bookIdOf, readBook
from utils.bookdir import Book, sourcePath


STEPS = ("part", "text", "md", "docx", "done")


def bookFrom(folder: Path, cfg: BookCfg) -> Book:
    """Book cho việc xem trạng thái: không báo lỗi khi chưa có chương hay file sách đã mất."""
    plan = {ch.key: ch.pages if cfg.kind == "pdf" else ch.spine for ch in cfg.chapters}
    return Book(name=cfg.title, kind=cfg.kind, src=sourcePath(cfg.source), work=folder, plan=plan)


def stepFiles(book: Book, key: str) -> dict[str, Path]:
    return {"part": book.partPath(key), "text": book.textPath(key), "md": book.tranPath(key),
            "docx": book.docxPath(key), "done": book.donePath(key)}


def readerOf(steps: dict[str, bool]) -> str | None:
    return next((s for s in ("done", "docx", "md") if steps[s]), None)


def chapterStatus(book: Book, cfg: BookCfg | None = None) -> list[dict[str, Any]]:
    cfg = cfg or readBook(book.work)
    titles = {ch.key: ch for ch in cfg.chapters}
    out = []
    for key in book.keys:
        steps = {s: p.is_file() for s, p in stepFiles(book, key).items()}
        ch = titles.get(key)
        out.append({"key": key, "title": ch.title if ch else "", "pages": ch.pages if ch else None,
                    "spine": ch.spine if ch else None, "steps": steps, "reader": readerOf(steps)})
    return out


def lastChange(folder: Path) -> float | None:
    times = [p.stat().st_mtime for p in (folder / "trans").rglob("*") if p.is_file()]
    return max(times) if times else None


def bookSummary(folder: Path) -> dict[str, Any]:
    cfg = readBook(folder)
    book = bookFrom(folder, cfg)
    chapters = chapterStatus(book, cfg)
    year, title = bookIdOf(folder)
    return {
        "year": year, "title": title, "stem": cfg.stem, "kind": cfg.kind, "source_ok": book.src.is_file(),
        "chapters": len(chapters),
        "counts": {s: sum(c["steps"][s] for c in chapters) for s in STEPS},
        "updated": lastChange(folder),
    }
