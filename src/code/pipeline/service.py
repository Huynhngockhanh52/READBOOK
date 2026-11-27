"""Lượt "pipeline" của hàng đợi chung: dựng lệnh (pipeline/command.py) và nhớ tuỳ chọn của cuốn sách cho lần sau."""
from __future__ import annotations

from typing import Any

from pipeline.command import buildCommand
from slide import service as slide_service
from translate import service as trans_service
from translate.workspace import readBook, writeOptions
from utils.config import ConfigError


def commandFor(settings: Any, run: dict[str, Any]) -> list[str]:
    if run.get("steps") != "all":
        raise ConfigError("Lượt Pipeline chạy cả các khâu: steps phải là \"all\"")
    folder = slide_service.runFolder(settings, run)
    return buildCommand(folder, list(run.get("keys") or []), str(run.get("model")), dict(run.get("options") or {}))


def rememberOptions(settings: Any, run: dict[str, Any]) -> None:
    """Nhớ tuỳ chọn dịch, tuỳ chọn slide và lựa chọn Duyệt / Xuất PDF của Pipeline vào [options] của book.toml (chỉ
    sửa [options], ghi chú tay giữ nguyên)."""
    year, title = run["year"], run["title"]
    options = dict(run.get("options") or {})
    trans_service.rememberOptions(settings, year, title, run["model"],
                                      {k: options[k] for k in ("columns", "ocr") if k in options})
    slide_service.rememberOptions(settings, year, title, options.get("slide_model", "codex"), options.get("template"))
    folder = slide_service.runFolder(settings, run)
    writeOptions(folder, {**readBook(folder).options, "pipeline_review": options.get("review", "skip"),
                          "pipeline_pdf": bool(options.get("pdf", True))})
