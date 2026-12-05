"""Study page extras (design 18c § 4–5), admin only like the rest of /api/terms:
- GET /api/terms/figure?book=<stem>&label=<Figure 3-15>: the figure cut from the book page (PNG, cut once, kept in
  data/terminology/figures/<stem>/);
- PUT /api/terms/page/{key}/mine: "Ghi chú của tôi" and Đã hiểu / Học sau, written into terms/<key>.md as the
  person's own ("ban": the model never replaces them).
"""
from __future__ import annotations

import re

from fastapi import APIRouter, Depends
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

from app.api.deps import get_settings, needAdmin
from app.config import Settings
from app.errors import InvalidInput, NotFound
from terminology.api import libraryBook, pathsOf
from terminology.figures import figurePng
from terminology.paths import readText, writeAtomic
from terminology.scope import bookFile
from terminology.termfile import parseTerm, renderTerm

router = APIRouter(prefix="/api/terms", dependencies=[Depends(needAdmin)])
LEARN = ("", "HIEU", "SAU")                       # not marked, understood (Đã hiểu), later (Học sau)


@router.get("/figure")
def figure(book: str, label: str, settings: Settings = Depends(get_settings)):
    if "/" in book or "\\" in book or ".." in book:
        raise NotFound("Không có sách này")
    src = bookFile(settings.sources_dir, libraryBook(settings, book)["files"])
    png = figurePng(pathsOf(settings), book, label, src if src and src.suffix.lower() == ".pdf" else None)
    if png is None:
        raise NotFound(f"Không cắt được {label} trong {book}")
    return FileResponse(png, media_type="image/png", headers={"Cache-Control": "private, max-age=86400"})


class MineIn(BaseModel):
    note: str | None = Field(default=None, max_length=20000)
    learn: str | None = None


@router.put("/page/{key}/mine")
def saveMine(key: str, body: MineIn, settings: Settings = Depends(get_settings)):
    if not re.fullmatch(r"[0-9a-f]{10}", key):
        raise NotFound("Không có trang học này")
    f = pathsOf(settings).terms / f"{key}.md"
    if not f.is_file():
        raise NotFound("Không có trang học này")
    if body.learn is not None and body.learn not in LEARN:
        raise InvalidInput(f"Trạng thái học không hợp lệ: {body.learn}")
    meta, sections = parseTerm(readText(f))
    by = dict(meta.pop("by", {}))
    if body.note is not None:
        sections["mine"] = body.note.strip()
        by["mine"] = "ban"
    if body.learn is not None:
        meta["learn"] = body.learn
    writeAtomic(f, renderTerm({**meta, "by": by}, sections))
    return {"ok": True, "learn": meta.get("learn", ""), "note": sections.get("mine", "")}
