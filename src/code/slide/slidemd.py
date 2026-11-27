"""Định dạng slide Markdown: đầu ra bước 3, đầu vào bước 4.

    ## SLIDE 3. 03.main_def
    **Script:** lời giảng (vào speaker notes)
    ### TITLE
    Tên mục
    ### TXT1
    - Ý chính

Số sau SLIDE không quan trọng: khi ghi lại, các slide được đánh số liên tục từ 1.
Chữ nằm trước slide đầu tiên (lời dẫn của model) bị bỏ qua.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field


SLIDE_RE = re.compile(r"^##\s+SLIDE\s+\d+\s*[.:]\s*(.+?)\s*$", re.IGNORECASE)
SCRIPT_RE = re.compile(r"^\*\*Script:\*\*\s*(.*)$", re.IGNORECASE)
FIELD_RE = re.compile(r"^###\s+(\S+)\s*$")
FENCE_RE = re.compile(r"^\s*(`{3,}|~{3,})")


class SlideError(ValueError):
    """Markdown slide sai định dạng, hoặc dùng layout/ô không có trong template."""


@dataclass
class Slide:
    layout: str
    script: str = ""
    fields: dict[str, str] = field(default_factory=dict)  # tên ô -> Markdown


def parseSlides(text: str) -> list[Slide]:
    slides: list[Slide] = []
    key: str | None = None  # "**Script**" hoặc tên ô đang đọc
    buf: list[str] = []
    fence = ""

    def flush() -> None:
        val = "\n".join(buf).strip()
        buf.clear()
        if not slides:
            return
        cur = slides[-1]
        where = f"Slide {len(slides)} ({cur.layout})"
        if key == "**Script**":
            if cur.script:
                raise SlideError(f"{where}: có hai dòng **Script:**")
            cur.script = val
        elif key:
            if key in cur.fields:
                raise SlideError(f"{where}: ô {key} xuất hiện hai lần")
            if val:
                cur.fields[key] = val
        elif val:
            raise SlideError(f"{where}: có chữ nằm ngoài Script và các ô: {val[:80]!r}")

    for line in text.splitlines():
        mark = FENCE_RE.match(line)
        if mark:
            if not fence:
                fence = mark.group(1)[0]
            elif mark.group(1)[0] == fence:
                fence = ""
        elif not fence:
            head = SLIDE_RE.match(line)
            if head:
                flush()
                slides.append(Slide(head.group(1)))
                key = None
                continue
            script = SCRIPT_RE.match(line) if slides else None
            if script:
                flush()
                key = "**Script**"
                buf.append(script.group(1))
                continue
            name = FIELD_RE.match(line) if slides else None
            if name:
                flush()
                key = name.group(1)
                continue
        buf.append(line)
    flush()
    if not slides:
        raise SlideError("Không có slide nào (cần dòng '## SLIDE N. <layout>').")
    return slides


def checkSlides(slides: list[Slide], layouts: dict[str, tuple[str, ...]]) -> None:
    """Layout và ô phải có trong template, slide nào cũng có Script."""
    for n, s in enumerate(slides, start=1):
        if s.layout not in layouts:
            raise SlideError(
                f"Slide {n}: layout {s.layout!r} không có trong template. "
                f"Các layout: {', '.join(layouts)}"
            )
        bad = [f for f in s.fields if f not in layouts[s.layout]]
        if bad:
            raise SlideError(
                f"Slide {n} ({s.layout}): ô {', '.join(bad)} không thuộc layout này. "
                f"Các ô: {', '.join(layouts[s.layout])}"
            )
        if not s.script:
            raise SlideError(f"Slide {n} ({s.layout}): thiếu **Script:**")


def renderSlides(slides: list[Slide]) -> str:
    blocks = []
    for n, s in enumerate(slides, start=1):
        lines = [f"## SLIDE {n}. {s.layout}", "", f"**Script:** {s.script}"]
        for name, val in s.fields.items():
            lines += ["", f"### {name}", "", val]
        blocks.append("\n".join(lines))
    return "\n\n".join(blocks) + "\n"
