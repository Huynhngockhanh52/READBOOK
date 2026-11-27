"""Lệnh cho một lượt "pipeline" của hàng đợi chung (app/services/runqueue.py): chạy pipeline/run.py cho một cuốn.

Lượt là {kind: "pipeline", year, title, steps: "all", keys, model, options}; options gồm
    columns, ocr        tuỳ chọn dịch (như lượt "translate")
    review              "skip" (mặc định: slide lấy DOCX, không chờ) | "wait" (chờ duyệt xong mới làm slide)
    slide_model         model cho bước 2, 3 của slide (mặc định codex)
    template            template slide
    pdf                 xuất PDF ở bước 5 (mặc định true)
buildCommand kiểm tra tham số trước khi xếp hàng (sai thì ConfigError). Không bao giờ có --overwrite: Pipeline chỉ làm
phần còn thiếu, không đụng bản đã có (kể cả bản sửa tay).
"""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from slide.service import buildCommand as slideCommand
from translate.command import buildCommand as transCommand
from translate.workspace import readBook
from utils.config import ConfigError, getRoot
from utils.llm import MODELS

OPTIONS = ("columns", "ocr", "review", "slide_model", "template", "pdf")
REVIEWS = ("skip", "wait")


def buildCommand(folder: Path, keys: list[str], model: str, options: dict[str, Any],
                 python: str = sys.executable) -> list[str]:
    unknown = set(options) - set(OPTIONS)
    if unknown:
        raise ConfigError(f"Tuỳ chọn không hợp lệ: {', '.join(sorted(unknown))}")
    review = options.get("review", "skip")
    if review not in REVIEWS:
        raise ConfigError(f"Duyệt phải là skip hoặc wait: {review!r}")
    slide_model = options.get("slide_model", "codex")
    if slide_model not in MODELS:
        raise ConfigError(f"Model slide không hợp lệ: {slide_model!r} (chọn một trong {', '.join(MODELS)})")
    pdf = options.get("pdf", True)
    if not isinstance(pdf, bool):
        raise ConfigError("pdf phải là true/false")
    if readBook(folder).kind != "pdf" and (options.get("ocr") or "columns" in options):
        raise ConfigError("Số cột và OCR chỉ dùng cho sách PDF")
    # the two stages check their own part (model, chapters, columns / ocr, template) exactly as their own runs do
    transCommand(folder, "1234", keys, model, {k: options[k] for k in ("columns", "ocr") if k in options}, python)
    slideCommand(folder, "1234", keys, slide_model, {"template": options["template"]} if "template" in options else {},
                 python)
    cmd = [python, str(getRoot() / "src" / "code" / "pipeline" / "run.py"), "-i", str(folder), "-m", model]
    if keys:
        cmd += ["-p", ",".join(keys)]
    if "columns" in options:
        cmd += ["-c", str(options["columns"])]
    if options.get("ocr"):
        cmd.append("--ocr")
    cmd += ["--review", review, "--slide-model", slide_model]
    if "template" in options:
        cmd += ["-t", options["template"]]
    if not pdf:
        cmd.append("--no-pdf")
    return cmd
