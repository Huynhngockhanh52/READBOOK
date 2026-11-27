"""Bước 2 (PDF): trích text từng chương bằng PyMuPDF rồi gom đoạn thành khối.

part/Sách_01.pdf -> text/Sách_01_text.txt (khối ngăn bởi '==========').
PDF toàn ảnh (bản scan) không có lớp chữ: chạy với --ocr (xem translate/ocr).
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pymupdf

from translate.ocr import OcrEngine, ocrPdf
from utils.bookdir import Book
from utils.chunk import getParas, makeText, packBlocks
from utils.fileio import writeAtomic
from utils.runlog import RunLog, eachPart


LOW_TEXT = 50  # trung bình ít hơn số ký tự này mỗi trang: có thể là PDF ảnh


class ExtractError(RuntimeError):
    """Không trích được text."""


def sortBlocks(blocks: list[Any], cols: int, width: float) -> list[str]:
    """Sắp block theo thứ tự đọc: hết cột trái rồi sang cột phải."""
    groups: list[list[tuple[float, float, str]]] = [[] for _ in range(cols)]
    col_w = width / cols
    for b in blocks:
        x0, y0, _, _, text = b[:5]
        if not text.strip():
            continue
        groups[min(int(x0 / col_w), cols - 1)].append((x0, y0, text))
    ordered: list[str] = []
    for g in groups:
        g.sort(key=lambda t: (t[1], t[0]))
        ordered.extend(t[2] for t in g)
    return ordered


def readPdf(path: Path, cols: int = 1) -> tuple[str, int]:
    """(text các trang nối bằng một dòng trống, số trang)."""
    with pymupdf.open(path) as doc:
        pages = [
            "\n".join(sortBlocks(p.get_text("blocks"), cols, p.rect.width)).strip()
            for p in doc
        ]
    return "\n\n".join(pages), len(pages)


def fixNewline(text: str) -> str:
    """Giống bản cũ (đi qua một lần ghi/đọc file văn bản trên Windows):
    '\\r\\n' thành dòng trống, '\\r' đơn thành xuống dòng."""
    return text.replace("\r\n", "\n\n").replace("\r", "\n")


def extractPdf(
    book: Book,
    keys: list[str],
    overwrite: bool,
    log: RunLog,
    limit: int,
    cols: int = 1,
    ocr: bool = False,
    verbose: bool = False,
) -> list[str]:
    """Trả về danh sách chương bị lỗi."""
    engine: OcrEngine | None = None

    def work(key: str, src: Path, out: Path) -> str:
        nonlocal engine
        if ocr:
            engine = engine or OcrEngine()
            text, pages, conf = ocrPdf(src, engine, cols, verbose)
            how = f"OCR {pages} trang, tin cậy {conf:.2f} | "
        else:
            text, pages = readPdf(src, cols)
            how = ""
        paras = getParas(fixNewline(text))
        if not paras:
            raise ExtractError("không có chữ, có thể là PDF ảnh: chạy lại với --ocr")
        chunks, over = packBlocks(paras, limit)
        writeAtomic(out, makeText(chunks))
        note = f" | {over} đoạn dài hơn {limit:,} ký tự" if over else ""
        if not ocr and len(text.strip()) < LOW_TEXT * pages:
            note += " | rất ít chữ, có thể là PDF ảnh: thử --ocr"
        return f"xong | {how}{len(paras)} đoạn → {len(chunks)} khối{note}"

    return eachPart(
        log, keys, lambda k: (book.partPath(k), book.textPath(k)), work,
        overwrite, "chưa có file part (bước 1)",
    )
