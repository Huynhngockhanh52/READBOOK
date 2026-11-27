"""Lệnh chạy translate/pipeline.py cho một lượt "translate" của hàng đợi chung (app/services/runqueue.py).

Mỗi lượt là {kind, year, title, steps, keys, model, options}; buildCommand kiểm tra tham số trước khi xếp hàng.
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from translate.workspace import readBook
from utils.config import ConfigError, getRoot
from utils.llm import MODELS


def isInt(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def buildCommand(folder: Path, steps: str, keys: list[str], model: str, options: dict[str, Any],
                 python: str = sys.executable) -> list[str]:
    """Lệnh chạy pipeline cho một lượt; tham số sai thì ConfigError (kiểm tra trước khi xếp hàng)."""
    if not steps or any(c not in "1234" for c in steps):
        raise ConfigError(f"Bước chỉ gồm các số 1-4, ví dụ 12 hoặc 34: {steps!r}")
    if model not in MODELS:
        raise ConfigError(f"Model không hợp lệ: {model!r} (chọn một trong {', '.join(MODELS)})")
    known = [ch.key for ch in readBook(folder).chapters]
    bad = [k for k in keys if k not in known]
    if bad:
        raise ConfigError(f"Không có chương {', '.join(bad)} trong book.toml")
    unknown = set(options) - {"columns", "ocr", "overwrite", "limit", "timeout"}
    if unknown:
        raise ConfigError(f"Tuỳ chọn không hợp lệ: {', '.join(sorted(unknown))}")
    cmd = [python, str(getRoot() / "src" / "code" / "translate" / "pipeline.py"),
           "-i", str(folder), "-s", "".join(sorted(set(steps))), "-m", model]
    if keys:
        cmd += ["-p", ",".join(keys)]
    if "columns" in options:
        if not isInt(options["columns"]) or not 1 <= options["columns"] <= 4:
            raise ConfigError("Số cột phải từ 1 đến 4")
        cmd += ["-c", str(options["columns"])]
    for flag in ("ocr", "overwrite"):
        if flag in options:
            if not isinstance(options[flag], bool):
                raise ConfigError(f"{flag} phải là true/false")
            if options[flag]:
                cmd.append(f"--{flag}")
    for name in ("limit", "timeout"):
        if name in options:
            if not isInt(options[name]) or options[name] < 1:
                raise ConfigError(f"{name} phải là số nguyên > 0")
            cmd += [f"--{name}", str(options[name])]
    return cmd
