"""Bước 3: bản tóm tắt -> nội dung slide Markdown.

slide/sum/Sách_01_sum.md -> slide/section/Sách_01_slide.md

Prompt sum2slide.md được điền sẵn mô tả layout ({LAYOUTS}) lấy từ <template>.yaml.
Kết quả được kiểm tra (layout, ô, Script) trước khi ghi; sai thì chương đó báo lỗi.
Bản tóm tắt dài hơn --limit thì gửi từng phần trong cùng hội thoại (sum2slide_next.md).
"""

from __future__ import annotations

from functools import partial
from pathlib import Path

from slide.layout import Tpl
from slide.slidemd import checkSlides, parseSlides, renderSlides
from utils.bookdir import Book
from utils.config import INSTR_DIR, ConfigError, readPrompt
from utils.fileio import writeAtomic
from utils.llm import Backend, LlmOpt, askMd
from utils.runlog import RunLog, llmParts


PROMPT = INSTR_DIR / "sum2slide.md"
FOLLOW = PROMPT.with_name("sum2slide_next.md")
LAYOUT_TAG = "{LAYOUTS}"


def slidePrompt(tpl: Tpl) -> str:
    text = readPrompt(PROMPT)
    if LAYOUT_TAG not in text:
        raise ConfigError(f"Prompt {PROMPT.name} thiếu chỗ chèn {LAYOUT_TAG}.")
    return text.replace(LAYOUT_TAG, tpl.text)


def slidePart(src: Path, out: Path, backend: Backend, opt: LlmOpt, tpl: Tpl) -> str:
    replies = askMd(backend, src.read_text(encoding="utf-8"), opt)
    slides = [s for r in replies for s in parseSlides(r)]
    checkSlides(slides, tpl.layouts)
    writeAtomic(out, renderSlides(slides))
    return f"xong | {len(replies)} phiên | {len(slides)} slide"


def slideBook(book: Book, keys: list[str], opt: LlmOpt, tpl: Tpl, overwrite: bool,
              log: RunLog) -> list[str]:
    return llmParts(
        log, keys, lambda k: (book.sumPath(k), book.slidePath(k)),
        partial(slidePart, tpl=tpl), opt, overwrite,
        "chưa có bản tóm tắt (bước 2)", "tạo slide",
    )
