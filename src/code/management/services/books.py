"""Use cases on a single book: reading it, editing it in the app, opening its file."""
from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass

from app.config import LEVELS, MARKS, MAX_FIELDS_PER_BOOK, STATUSES, Settings
from app.db import transaction
from app.errors import InvalidInput, NotFound
from management.repositories import books as books_repo
from management.repositories import fields as fields_repo
from management.services import summary
from app.services.opener import open_with_default_app


PUBS = ("pub", "draft", "paper")
PUB_INFO = ("source", "upto", "date", "note")


@dataclass
class BookChanges:
    status: str | None = None
    note: str | None = None
    summary: str | None = None
    learn: str | None = None
    field_ids: list[int] | None = None
    tags: list[str] | None = None
    level: str | None = None
    marks: list[str] | None = None       # the admin's own marks: not 'content', no change to meta_by
    source: str | None = None            # the label: 'claude' (LLM, may rewrite) | 'duyet' (checked) | 'ban' (by hand)
    pub: str | None = None               # publication: pub | draft | paper (admin data, not content)
    pub_info: dict | None = None         # details of a draft: {source, upto, date, note}


def get_book(con: sqlite3.Connection, book_id: int) -> dict:
    book = books_repo.get_for_api(con, book_id)
    if book is None:
        raise NotFound(f"Không có sách #{book_id}")
    return book


def update_book(con: sqlite3.Connection, settings: Settings, book_id: int, changes: BookChanges) -> dict:
    get_book(con, book_id)
    values: dict = {}
    if changes.status is not None:
        if changes.status not in STATUSES:
            raise InvalidInput(f"Trạng thái không hợp lệ: {changes.status}")
        values["status"] = changes.status
    if changes.note is not None:
        values["note"] = changes.note.strip() or None
    if changes.marks is not None:
        bad = [m for m in changes.marks if m not in MARKS]
        if bad:
            raise InvalidInput(f"Đánh dấu không hợp lệ: {', '.join(bad)}")
    if changes.pub is not None:
        if changes.pub not in PUBS:
            raise InvalidInput(f"Phát hành không hợp lệ: {changes.pub}")
        values["pub"] = changes.pub
    if changes.pub_info is not None:
        bad = set(changes.pub_info) - set(PUB_INFO)
        if bad or any(not isinstance(v, str) or len(v) > 200 for v in changes.pub_info.values()):
            raise InvalidInput(f"Chi tiết phát hành không hợp lệ: {', '.join(sorted(bad)) or 'giá trị'}")
        values["pub_info"] = json.dumps({k: changes.pub_info.get(k, "") for k in PUB_INFO}, ensure_ascii=False)
    content = (changes.summary, changes.learn, changes.field_ids, changes.tags, changes.level)
    content_edited = any(v is not None for v in content)
    if changes.level is not None:
        if changes.level not in (*LEVELS, ""):
            raise InvalidInput(f"Cấp độ không hợp lệ: {changes.level}")
        values["level"] = changes.level or None
    if changes.summary is not None:
        values["summary"] = changes.summary.strip() or None
    if changes.learn is not None:
        values["learn"] = changes.learn.strip() or None
    if content_edited:
        values["meta_by"] = "ban"

    with transaction(con):
        if changes.field_ids is not None:
            ids = list(dict.fromkeys(changes.field_ids))
            if len(ids) > MAX_FIELDS_PER_BOOK:
                raise InvalidInput(f"Một cuốn tối đa {MAX_FIELDS_PER_BOOK} lĩnh vực")
            unknown = set(ids) - fields_repo.existing_ids(con, ids)
            if unknown:
                raise InvalidInput(f"Lĩnh vực không tồn tại: {sorted(unknown)}")
            books_repo.set_fields(con, book_id, ids, auto=False)
        if changes.tags is not None:
            books_repo.set_tags(con, book_id, changes.tags)
        if changes.marks is not None:
            books_repo.set_marks(con, book_id, list(dict.fromkeys(changes.marks)))
        books_repo.update(con, book_id, **values)
        if content_edited:          # keep data/summaries/<stem>.md in step with what the admin typed
            summary.saveMd(con, settings, book_id)
    if changes.source is not None:
        setSource(con, settings, book_id, changes.source)
    return get_book(con, book_id)


SOURCES = ("claude", "duyet", "ban")


def setSource(con: sqlite3.Connection, settings: Settings, book_id: int, source: str) -> None:
    """Change the label of a book's information after the admin looked at it:
    'duyet' = checked and fine (kept from the LLM), 'ban' = treat as edited by hand, 'claude' = the LLM may rewrite it."""
    if source not in SOURCES:
        raise InvalidInput(f"Nhãn không hợp lệ: {source}")
    book = books_repo.get(con, book_id)
    if source == "ban":
        by, reviewed = "ban", False
    else:
        by = "claude" if book["summary"] else (book["meta_by"] if book["meta_by"] != "ban" else "auto")
        reviewed = source == "duyet"
    values = {"meta_by": by, "reviewed": int(reviewed)}
    md = summary.mdPath(settings, book["stem"])
    with transaction(con):
        if md.exists():
            text = summary.setFrontMatter(md.read_text(encoding="utf-8"), "claude" if by == "auto" else by, reviewed)
            md.write_text(text, encoding="utf-8")
            values["meta_hash"] = summary.textHash(text)
        books_repo.update(con, book_id, **values)


def open_book(con: sqlite3.Connection, settings: Settings, book_id: int, fmt: str) -> str:
    files = {f["format"]: f["filename"] for f in books_repo.files_of(con, book_id)}
    if not files:
        raise NotFound(f"Không có sách #{book_id}")
    if fmt not in files:
        raise InvalidInput(f"Cuốn này không có bản {fmt.upper()}")
    path = settings.sources_dir / files[fmt]
    if not path.exists():
        raise NotFound(f"Không thấy file {files[fmt]} trong sources (hãy bấm Quét lại)")
    open_with_default_app(path)
    return files[fmt]
