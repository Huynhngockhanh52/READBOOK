"""Đọc một file PPTX đã dựng cho trang Slide trên web: danh sách slide, template, số slide.

Lấy từ chính file PPTX (không từ section/*.md) để luôn khớp với PDF, kể cả khi PPTX được sửa tay trong PowerPoint.
- templateOf, slideCount: chỉ đọc vài mục trong file zip (nhanh, dùng cho bảng trạng thái mọi chương).
- slideList: mở bằng python-pptx; tiêu đề = ô tiêu đề, không có thì dòng chữ đầu tiên của slide; lời giảng = notes.
"""

from __future__ import annotations

import html
import re
import zipfile
from pathlib import Path

from pptx import Presentation

from utils.config import ConfigError, shortPaths


CATEGORY_RE = re.compile(r"<(?:\w+:)?category>\s*template:([^<]+?)\s*</(?:\w+:)?category>")
SLIDE_RE = re.compile(r"ppt/slides/slide\d+\.xml")


def templateOf(pptx: Path) -> str | None:
    """Tên template bước 4 ghi vào thuộc tính file ("template:<tên>"); None nếu không có (file cũ, sửa tay...)."""
    try:
        with zipfile.ZipFile(pptx) as arc:
            xml = arc.read("docProps/core.xml").decode("utf-8", errors="replace")
    except (OSError, KeyError, zipfile.BadZipFile):
        return None
    m = CATEGORY_RE.search(xml)
    return html.unescape(m.group(1)) if m else None


def slideCount(pptx: Path) -> int:
    try:
        with zipfile.ZipFile(pptx) as arc:
            return sum(1 for name in arc.namelist() if SLIDE_RE.fullmatch(name))
    except (OSError, zipfile.BadZipFile):
        return 0


def oneLine(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("\x0b", " ")).strip()


def firstLine(text: str) -> str:
    return next((oneLine(line) for line in text.replace("\x0b", "\n").splitlines() if line.strip()), "")


def slideTitle(slide) -> str:
    title = slide.shapes.title
    if title is not None and title.has_text_frame and title.text_frame.text.strip():
        return oneLine(title.text_frame.text)
    for shape in slide.shapes:
        if shape.has_text_frame:
            line = firstLine(shape.text_frame.text)
            if line:
                return line
    return ""


def slideList(pptx: Path) -> list[dict]:
    """[{n, title, notes, page, hidden}] theo thứ tự slide (n đếm từ 1). PowerPoint bỏ slide ẩn khỏi PDF (đã thử
    với PowerPoint thật), nên page là số trang trong PDF tính trên các slide không ẩn; slide ẩn có page None."""
    try:
        prs = Presentation(str(pptx))
    except Exception as exc:  # file hỏng, đang ghi dở...: báo rõ thay vì lỗi 500
        raise ConfigError(f"Không đọc được {pptx.name}: {shortPaths(str(exc))}") from exc
    out = []
    page = 0
    for n, slide in enumerate(prs.slides, 1):
        frame = slide.notes_slide.notes_text_frame if slide.has_notes_slide else None    # None: notes box deleted
        notes = frame.text.strip() if frame is not None else ""
        hidden = slide._element.get("show") in ("0", "false")
        page += 0 if hidden else 1
        out.append({"n": n, "title": slideTitle(slide), "notes": notes.replace("\x0b", "\n"),
                    "page": None if hidden else page, "hidden": hidden})
    return out
