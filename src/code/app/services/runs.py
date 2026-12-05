"""Các loại lượt chạy của hàng đợi chung (app/services/runqueue.py): dựng lệnh, chọn làn, dọn dẹp khi dừng,
nhớ tuỳ chọn của cuốn sách.

    kind "translate"  translate/pipeline.py, bước 1-4; bước gọi AI: 3 (dịch)
    kind "slide"      slide/pipeline.py, bước 1-5;     bước gọi AI: 2 (tóm tắt), 3 (soạn slide)
    kind "pipeline"   pipeline/run.py, cả cuốn: dịch → duyệt hay không → slide (steps "all"); luôn vào làn "ai"

Lượt có ít nhất một bước gọi AI vào làn "ai" (cả lượt, để giữ thứ tự các bước), còn lại vào làn "quick".
"""

from __future__ import annotations

from typing import Any

from pipeline import service as pipe_service
from terminology import service as term_service
from slide import pdf
from slide import service as slide_service
from translate import service as translate_service
from utils.config import ConfigError


KINDS = ("translate", "slide", "pipeline", "term")
AI_STEPS = {"translate": "3", "slide": "23"}


def kindOf(run: dict[str, Any]) -> str:
    kind = run.get("kind")
    if kind not in KINDS:
        raise ConfigError(f"Loại lượt chạy không hợp lệ: {kind!r} (chọn {' hoặc '.join(KINDS)})")
    return kind


def laneOf(run: dict[str, Any]) -> str:
    if run.get("kind") == "pipeline":                   # it translates: always the AI lane
        return "ai"
    if run.get("kind") == "term":                       # steps 1-2 read files only; 3-4 and f (AI filter) call the AI
        return "ai" if set(str(run.get("steps") or "")) & {"3", "4", "f"} else "quick"
    return "ai" if set(str(run.get("steps") or "")) & set(AI_STEPS.get(run.get("kind"), "")) else "quick"


def commandFor(settings: Any, run: dict[str, Any]) -> list[str]:
    kind = kindOf(run)
    if kind == "pipeline":
        return pipe_service.commandFor(settings, run)
    if kind == "term":
        return term_service.commandFor(settings, run)
    if kind == "slide":
        return slide_service.commandFor(settings, run)
    return translate_service.commandFor(settings, run)


def afterStop(settings: Any, run: dict[str, Any]) -> None:
    """Lượt slide có bước 5 (hay lượt pipeline có xuất PDF) bị dừng: tắt PowerPoint do bước 5 mở (nằm ngoài cây
    process của lượt)."""
    slide5 = run.get("kind") == "slide" and "5" in str(run.get("steps") or "")
    whole = run.get("kind") == "pipeline" and (run.get("options") or {}).get("pdf", True) is not False
    if slide5 or whole:
        pdf.killOwned(slide_service.pidFile(settings, run), since=run.get("_wall", 0.0))


def remember(settings: Any, run: dict[str, Any]) -> None:
    """Sau khi xếp hàng: nhớ model / tuỳ chọn để lần sau form điền sẵn."""
    options = dict(run.get("options") or {})
    if kindOf(run) == "term":                           # nothing to remember: the field sits in the page's form
        return
    if kindOf(run) == "pipeline":
        pipe_service.rememberOptions(settings, run)
    elif kindOf(run) == "slide":
        slide_service.rememberOptions(settings, run["year"], run["title"], run["model"], options.get("template"))
    else:
        translate_service.rememberOptions(settings, run["year"], run["title"], run["model"], options)
