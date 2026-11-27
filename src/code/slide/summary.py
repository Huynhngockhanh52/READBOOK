"""Bước 2: tóm tắt từng chương.

slide/md/Sách_01.md -> slide/sum/Sách_01_sum.md

Mỗi chương một hội thoại với prompt summary_chapter.md. Chương dài hơn --limit thì
chia theo đoạn và gửi lần lượt trong cùng hội thoại (mẫu summary_next.md), rồi nối
các phần tóm tắt. Lỗi hay hết quota giữa chừng thì chưa ghi file, lần sau làm lại cả chương.
"""

from __future__ import annotations

from pathlib import Path

from utils.bookdir import Book
from utils.config import INSTR_DIR
from utils.fileio import writeAtomic
from utils.llm import Backend, LlmOpt, askMd
from utils.runlog import RunLog, llmParts


PROMPT = INSTR_DIR / "summary_chapter.md"
FOLLOW = PROMPT.with_name("summary_next.md")


def sumPart(src: Path, out: Path, backend: Backend, opt: LlmOpt) -> str:
    replies = askMd(backend, src.read_text(encoding="utf-8"), opt)
    writeAtomic(out, "\n\n".join(r.strip() for r in replies) + "\n")
    return f"xong | {len(replies)} phiên"


def sumBook(book: Book, keys: list[str], opt: LlmOpt, overwrite: bool, log: RunLog) -> list[str]:
    return llmParts(
        log, keys, lambda k: (book.mdPath(k), book.sumPath(k)), sumPart,
        opt, overwrite, "chưa có Markdown (bước 1)", "tóm tắt",
    )
