"""Lượt "term" của hàng đợi chung: kiểm tham số và dựng lệnh terminology/run.py.

Lượt là {kind: "term", year: "terms", title: "Thuật ngữ", steps: "1" | "2" | "12", keys: [stem…], model, options};
options: field (id lĩnh vực), scope_name (tên hiện trong hàng đợi), model, redo (bước AI, giai đoạn B).
Mọi lượt Terminology cùng (year, title), nên hàng đợi chỉ cho một lượt Terminology mỗi lúc.
"""
from __future__ import annotations

import sys
from typing import Any

from utils.config import ConfigError, getRoot

YEAR, TITLE = "terms", "Thuật ngữ"
STEPS = ("1", "2", "12", "f")                       # f: AI lọc thuật ngữ của các cuốn trong keys (gọi model)
OPTIONS = ("field", "scope_name", "model", "redo")


def commandFor(settings: Any, run: dict[str, Any], python: str = sys.executable) -> list[str]:
    if run.get("year") != YEAR or run.get("title") != TITLE:
        raise ConfigError(f'Lượt Thuật ngữ phải có year "{YEAR}" và title "{TITLE}"')
    steps = str(run.get("steps") or "")
    if steps not in STEPS:
        raise ConfigError(f"Bước Thuật ngữ không hợp lệ: {steps!r} (1, 2, 12, hoặc f: AI lọc thuật ngữ)")
    options = dict(run.get("options") or {})
    unknown = set(options) - set(OPTIONS)
    if unknown:
        raise ConfigError(f"Tuỳ chọn không hợp lệ: {', '.join(sorted(unknown))}")
    keys = [str(k) for k in run.get("keys") or []]
    if any(not k.strip() or any(c in k for c in "|/\\") or k.strip(". ") == "" for k in keys):
        raise ConfigError("Tên sách không được trống hay chứa | / \\")
    cmd = [python, str(getRoot() / "src" / "code" / "terminology" / "run.py"), "-s", steps,
           "--root", str(settings.term_dir), "--library", str(settings.db_path), "--sources", str(settings.sources_dir)]
    field = options.get("field")
    if field not in (None, ""):
        try:
            cmd += ["--field", str(int(field))]
        except (TypeError, ValueError):
            raise ConfigError(f"Lĩnh vực không hợp lệ: {field!r}") from None
    if steps == "f":
        if not keys:
            raise ConfigError("AI lọc thuật ngữ cần chỉ rõ cuốn sách")
        cmd += ["--model", str(run.get("model") or options.get("model") or "claude")]
    if keys:
        cmd += ["--books", "|".join(keys)]
    return cmd
