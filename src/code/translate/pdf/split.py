"""Bước 1 (PDF): cắt sách thành từng chương theo khoảng trang trong env_split.py.

part/Sách_01.pdf ... ; trang đánh số từ 1, lấy cả trang đầu và trang cuối.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pymupdf

from utils.bookdir import Book
from utils.fileio import writeAtomic
from utils.runlog import RunLog, eachPart


class SplitError(RuntimeError):
    """Không tách được một chương."""


def openPdf(path: Path) -> pymupdf.Document:
    try:
        doc = pymupdf.open(path)
    except Exception as exc:
        raise SplitError(f"Không đọc được PDF {path.name}: {exc}") from exc
    if doc.needs_pass and not doc.authenticate(""):
        doc.close()
        raise SplitError(f"PDF có mật khẩu: {path.name}")
    return doc


def pageRange(raw: Any, total: int) -> tuple[int, int]:
    ok = (
        isinstance(raw, (tuple, list))
        and len(raw) == 2
        and all(isinstance(v, int) and not isinstance(v, bool) for v in raw)
    )
    if not ok:
        raise SplitError(f"khoảng trang phải là (đầu, cuối), đang là {raw!r}")
    start, end = raw
    if start < 1 or end < start or end > total:
        raise SplitError(f"khoảng ({start}, {end}) sai, PDF có {total} trang")
    return start, end


def cutPages(doc: pymupdf.Document, start: int, end: int) -> bytes:
    with pymupdf.open() as part:
        part.insert_pdf(doc, from_page=start - 1, to_page=end - 1)
        if part.page_count != end - start + 1:
            raise SplitError("số trang sau khi cắt không khớp")
        part.set_metadata(doc.metadata or {})
        return part.tobytes(garbage=3, deflate=True)


def splitPdf(book: Book, keys: list[str], overwrite: bool, log: RunLog) -> list[str]:
    """Trả về danh sách chương bị lỗi."""
    with openPdf(book.src) as doc:

        def work(key: str, src: Path, out: Path) -> str:
            start, end = pageRange(book.plan[key], doc.page_count)
            writeAtomic(out, cutPages(doc, start, end))
            return f"xong | trang {start}-{end}"

        return eachPart(
            log, keys, lambda k: (book.src, book.partPath(k)), work, overwrite, ""
        )
