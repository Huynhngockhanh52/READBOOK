"""Nhật ký thay đổi của Terminology: logs/changes-YYYY-MM.log, mỗi dòng một thay đổi, chỉ ghi thêm.

Dòng: `YYYY-MM-DD HH:MM:SS  kind  phần 1  phần 2 …` (hai dấu cách giữa các phần). kind: notes | merge | index | ai.
"""
from __future__ import annotations

import unicodedata
from datetime import datetime

from terminology.paths import TermPaths

SEP = "  "


def fold(text: str) -> str:
    """Chữ thường, bỏ dấu tiếng Việt (để tìm không dấu)."""
    text = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    return "".join(c for c in text if not unicodedata.combining(c))


def logChange(paths: TermPaths, kind: str, *parts: str, when: datetime | None = None) -> str:
    when = when or datetime.now()
    line = SEP.join([when.strftime("%Y-%m-%d %H:%M:%S"), kind, *[str(p).replace("\n", " ") for p in parts]])
    paths.logs.mkdir(parents=True, exist_ok=True)
    with open(paths.logs / f"changes-{when:%Y-%m}.log", "a", encoding="utf-8", newline="\n") as f:
        f.write(line + "\n")
    return line


def readLog(paths: TermPaths, q: str = "", limit: int = 300) -> list[str]:
    """Mới nhất trước, qua mọi tháng; q: tìm không dấu, không phân biệt hoa thường."""
    want = fold(q.strip())
    rows: list[str] = []
    for f in sorted(paths.logs.glob("changes-*.log"), reverse=True):
        lines = f.read_text(encoding="utf-8").splitlines()
        for line in reversed(lines):
            if line and (not want or want in fold(line)):
                rows.append(line)
                if len(rows) >= limit:
                    return rows
    return rows
