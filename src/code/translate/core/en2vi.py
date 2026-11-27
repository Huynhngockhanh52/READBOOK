"""Bước 3: dịch text sang Markdown tiếng Việt.

text/Sách_01_text.txt -> tran/Sách_01_vi.md

Mỗi chương chia thành các phiên (tối đa --limit ký tự) và dịch trong một hội
thoại: tin đầu là prompt + phiên 1, các phiên sau gửi kèm mẫu ngắn
en2vi_next.md. Dịch đủ mọi phiên mới ghi file _vi.md; lỗi, hết quota hay
Ctrl+C giữa chừng thì chương đó chưa có file và lần chạy sau dịch lại cả chương.
"""

from __future__ import annotations

import re
import time
from pathlib import Path

from utils.bookdir import Book
from utils.chunk import planSess
from utils.console import fmtTime
from utils.fileio import writeAtomic
from utils.llm import Backend, LlmError, LlmOpt, sendAll, sessLimit
from utils.runlog import RunLog, llmParts


LOW_RATIO = 0.7
TAG_RE = re.compile(r"^\s*<van_ban>\s*(.*?)\s*</van_ban>\s*$", re.S)


def stripTag(text: str) -> str:
    """Bỏ cặp thẻ <van_ban> nếu model chép cả thẻ vào bản dịch."""
    match = TAG_RE.match(text)
    return match.group(1) if match else text


def transPart(src: Path, out: Path, backend: Backend, opt: LlmOpt) -> str:
    """Dịch một chương trong một hội thoại mới; trả về mô tả cho log."""
    text = src.read_text(encoding="utf-8")
    if not text.strip():
        raise LlmError("file text rỗng")
    begin = time.monotonic()
    sessions = planSess(text, sessLimit(opt))
    parts = [stripTag(r) for r in sendAll(backend, sessions, opt.verbose)]
    if not all(parts):
        raise LlmError("model trả về nội dung rỗng")
    result = "\n\n".join(parts) + "\n"
    writeAtomic(out, result)
    ratio = len(result) / len(text)
    warn = " ⚠ thiếu?" if ratio < LOW_RATIO else ""
    took = fmtTime(time.monotonic() - begin)
    return f"xong | {len(sessions)} phiên | VI/EN {ratio:.2f}{warn} | {took}"


def transBook(
    book: Book, keys: list[str], opt: LlmOpt, overwrite: bool, log: RunLog
) -> list[str]:
    """Dịch lần lượt từng chương; hết quota thì các chương sau để 'chưa' (log.quota)."""
    return llmParts(
        log, keys, lambda k: (book.textPath(k), book.tranPath(k)),
        transPart, opt, overwrite, "chưa có text (bước 2)", "dịch",
    )
