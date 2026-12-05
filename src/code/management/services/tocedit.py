"""Mục lục duyệt được: a hierarchical table of contents per book that the admin edits and approves.

The file data/management/toc/<stem>.md is the source:

    ---
    book_id: The Claude Code Operating Model (2026)
    status: draft            # draft | approved
    approved_at:
    ---
    - [bo_qua] Cover | 1
    - [chuong] 1. Claude Code as an Agent Framework | 9
      - [muc] From Command-Line assistant | 11

Two spaces of indent per level (at most 3); "| n" is the printed page. Without a file the book's bookmarks
(books.toc) are shown; their state is "bad" (none, one level only, or rows that are just a number) or "new".
Only an approved file replaces the bookmarks elsewhere (book window, Terminology notebook chapters).
"""
from __future__ import annotations

import hashlib
import os
import re
import tempfile
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path

from app.config import Settings

KINDS = ("chuong", "muc", "phu_luc", "bo_qua")
MAX_LEVEL = 3
LINE = re.compile(r"^(?P<ind>(?:  )*)- \[(?P<kind>\w+)\] (?P<title>.*?)(?: \| (?P<page>\d+))?\s*$")
FRONT = re.compile(r"^(cover|title page|copyright|dedication|contributors|about the (authors?|reviewers?)|table of contents|contents$|preface|foreword|"
                   r"what this book covers|who this book is for|to get the most|get in touch|free benefits|share your thoughts|download the|conventions used|acknowledg)", re.I)
PREFACE_KIDS = re.compile(r"^(what this book covers|who this book is for|to get the most|get in touch|free benefits|share your thoughts|download the|conventions used)", re.I)
BACK = re.compile(r"^(why subscribe|other books you may enjoy|packt is searching|index$|share your thoughts)", re.I)
APPENDIX = re.compile(r"^(afterword|epilogue|appendix|appendices|conclusion|glossary|bibliography|references)", re.I)


class StaleFile(Exception):
    """The file changed since it was read (hash mismatch): nothing was written."""


@dataclass
class Item:
    level: int
    kind: str
    title: str
    page: int | None = None


def fromBookmarks(raw: list) -> list[Item]:
    """[[level, title, page]] of books.toc → items (level capped at 3; level 1 = chương, deeper = mục)."""
    out = []
    for row in raw or []:
        level = max(1, min(MAX_LEVEL, int(row[0])))
        page = row[2] if len(row) > 2 and isinstance(row[2], int) and row[2] >= 0 else None
        out.append(Item(level, "chuong" if level == 1 else "muc", str(row[1]).strip(), page))
    return out


def isBad(raw: list) -> bool:
    """No bookmarks, one level only (4 rows or more), or a row that is only a chapter number."""
    if not raw:
        return True
    if any(str(r[1]).strip().isdigit() for r in raw):
        return True
    return len(raw) >= 4 and all(int(r[0]) == 1 for r in raw)


def autofix(items: list[Item]) -> list[Item]:
    """Suggestion for broken bookmarks (Packt style): "1" + next row → "1. Title" (chương), the rows after it become
    mục, front matter (Cover, Preface…) and back matter (Index, Other Books…) bỏ qua, Afterword / Appendix phụ lục."""
    numbered = any(i.title.strip().isdigit() for i in items)
    out, body, back, i = [], False, False, 0
    while i < len(items):
        it, title = items[i], items[i].title.strip()
        if title.isdigit() and i + 1 < len(items):
            nxt = items[i + 1]
            out.append(Item(1, "chuong", f"{title}. {nxt.title.strip()}", nxt.page if nxt.page is not None else it.page))
            body, back, i = True, False, i + 2
            continue
        i += 1
        if APPENDIX.match(title):
            out.append(Item(1, "phu_luc", title, it.page))
            back = True
        elif BACK.match(title) and (body or back):
            out.append(Item(1, "bo_qua", title, it.page))
        elif FRONT.match(title) and not body:
            out.append(Item(2 if PREFACE_KIDS.match(title) else 1, "bo_qua", title, it.page))
        elif back:
            out.append(Item(2, "phu_luc", title, it.page))
        elif body or not numbered:
            body = True
            level = min(MAX_LEVEL, it.level + 1) if numbered else it.level
            out.append(Item(level, "chuong" if level == 1 else "muc", title, it.page))
        else:
            out.append(Item(1, "bo_qua", title, it.page))      # before the first numbered chapter: front matter
    return out


def render(meta: dict, items: list[Item]) -> str:
    head = "\n".join(f"{k}: {meta.get(k) or ''}".rstrip() for k in ("book_id", "status", "approved_at"))
    body = "\n".join(f"{'  ' * (it.level - 1)}- [{it.kind}] {it.title}" + (f" | {it.page}" if it.page is not None else "") for it in items)
    return f"---\n{head}\n---\n{body}\n"


def parse(text: str) -> tuple[dict, list[Item]]:
    meta, items, lines = {}, [], text.splitlines()
    if lines and lines[0].strip() == "---":
        end = next((n for n in range(1, len(lines)) if lines[n].strip() == "---"), len(lines))
        for line in lines[1:end]:
            if ":" in line:
                k, v = line.split(":", 1)
                meta[k.strip()] = v.split("#", 1)[0].strip()
        lines = lines[end + 1:]
    for line in lines:
        m = LINE.match(line)
        if m:
            items.append(Item(len(m["ind"]) // 2 + 1, m["kind"], m["title"].strip(), int(m["page"]) if m["page"] else None))
    return meta, items


def tocFile(settings: Settings, stem: str) -> Path:
    return settings.data_dir / "toc" / f"{stem}.md"


def _hash(path: Path) -> str:
    return hashlib.sha1(path.read_bytes()).hexdigest() if path.is_file() else ""


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)
    os.replace(tmp, path)


def _log(settings: Settings, action: str, stem: str) -> None:
    now = datetime.now()
    settings.logs_dir.mkdir(parents=True, exist_ok=True)
    with (settings.logs_dir / f"toc-{now:%Y-%m}.log").open("a", encoding="utf-8") as f:
        f.write(f"{now:%Y-%m-%d %H:%M:%S}  {action:<8}  {stem}\n")


def _checkStem(stem: str) -> None:
    if not stem.strip() or any(c in stem for c in "/\\") or ".." in stem:
        raise ValueError("Tên sách không hợp lệ")


def _asItem(x) -> Item:
    it = x if isinstance(x, Item) else Item(int(x["level"]), str(x["kind"]), str(x["title"]), x.get("page"))
    if not 1 <= it.level <= MAX_LEVEL:
        raise ValueError(f"Cấp phải từ 1 đến {MAX_LEVEL}: {it.title!r}")
    if it.kind not in KINDS:
        raise ValueError(f"Loại dòng không hợp lệ: {it.kind!r}")
    if not it.title.strip() or "\n" in it.title:
        raise ValueError("Tên dòng không được trống hay xuống dòng")
    if it.page is not None and (not isinstance(it.page, int) or it.page < 0):
        raise ValueError(f"Trang không hợp lệ: {it.page!r}")
    return Item(it.level, it.kind, it.title.strip(), it.page)


def stateOf(settings: Settings, stem: str, raw: list) -> str:
    path = tocFile(settings, stem)
    if path.is_file():
        return "approved" if parse(path.read_text(encoding="utf-8"))[0].get("status") == "approved" else "draft"
    return "bad" if isBad(raw) else "new"


def readToc(settings: Settings, stem: str, raw: list) -> dict:
    path = tocFile(settings, stem)
    if path.is_file():
        meta, items = parse(path.read_text(encoding="utf-8"))
        state, approved_at = ("approved" if meta.get("status") == "approved" else "draft"), meta.get("approved_at") or ""
    else:
        items, state, approved_at = fromBookmarks(raw), ("bad" if isBad(raw) else "new"), ""
    return {"state": state, "items": [asdict(i) for i in items], "raw": raw or [], "hash": _hash(path), "approved_at": approved_at}


def saveDraft(settings: Settings, stem: str, items: list, hash_: str) -> dict:
    _checkStem(stem)
    clean = [_asItem(x) for x in items]
    path = tocFile(settings, stem)
    if _hash(path) != (hash_ or ""):
        raise StaleFile("File mục lục vừa được sửa ở nơi khác")
    _write(path, render({"book_id": stem, "status": "draft", "approved_at": ""}, clean))
    _log(settings, "NHÁP", stem)
    return {"state": "draft", "items": [asdict(i) for i in clean], "hash": _hash(path), "approved_at": ""}


def setApproved(settings: Settings, stem: str, hash_: str, approved: bool) -> dict:
    _checkStem(stem)
    path = tocFile(settings, stem)
    if not path.is_file() or _hash(path) != (hash_ or ""):
        raise StaleFile("Mục lục chưa lưu nháp, hoặc vừa được sửa ở nơi khác")
    _meta, items = parse(path.read_text(encoding="utf-8"))
    if approved and not any(i.kind != "bo_qua" for i in items):
        raise ValueError("Mục lục trống: thêm ít nhất một chương trước khi duyệt")
    when = f"{datetime.now():%Y-%m-%d %H:%M}" if approved else ""
    _write(path, render({"book_id": stem, "status": "approved" if approved else "draft", "approved_at": when}, items))
    _log(settings, "DUYỆT" if approved else "BỎ DUYỆT", stem)
    return {"state": "approved" if approved else "draft", "items": [asdict(i) for i in items], "hash": _hash(path), "approved_at": when}


def approvedItems(settings: Settings, stem: str) -> list[Item] | None:
    path = tocFile(settings, stem)
    if not path.is_file():
        return None
    meta, items = parse(path.read_text(encoding="utf-8"))
    return items if meta.get("status") == "approved" else None


def chapters(items: list[Item]) -> list[str]:
    """Titles of the level-1 chapters and appendices (the notebook skeleton)."""
    return [i.title for i in items if i.level == 1 and i.kind in ("chuong", "phu_luc")]
