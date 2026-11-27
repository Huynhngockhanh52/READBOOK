"""PDF ảnh -> text: vẽ từng trang thành ảnh rồi OCR."""

from __future__ import annotations

from pathlib import Path

import pymupdf

from translate.ocr.engine import OcrEngine
from translate.ocr.layout import pageText


DPI = 150  # đo trên sách mẫu: nhanh hơn 200 mà chữ đúng như nhau


def ocrPdf(
    path: Path, engine: OcrEngine, cols: int = 1, verbose: bool = False
) -> tuple[str, int, float]:
    """(text các trang nối bằng dòng trống, số trang, độ tin cậy trung bình)."""
    texts: list[str] = []
    scores: list[float] = []
    with pymupdf.open(path) as doc:
        total = doc.page_count
        for i, page in enumerate(doc, start=1):
            pix = page.get_pixmap(dpi=DPI)
            boxes = engine.read(pix.tobytes("png"))
            texts.append(pageText(boxes, cols, pix.width))
            scores.extend(b.score for b in boxes)
            if verbose:
                print(f"      OCR trang {i}/{total}", flush=True)
    conf = sum(scores) / len(scores) if scores else 0.0
    return "\n\n".join(texts), total, conf
