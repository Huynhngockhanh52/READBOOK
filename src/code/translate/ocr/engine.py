"""Bọc thư viện RapidOCR: ảnh một trang -> các khung chữ."""

from __future__ import annotations

import importlib.util

from translate.ocr.layout import Box, toBox


PKG = "rapidocr_onnxruntime"
HINT = "Chưa cài thư viện OCR. Cài bằng: pip install -r requirements-ocr.txt"


class OcrError(RuntimeError):
    """Không chạy được OCR."""


def checkOcr() -> None:
    """Báo lỗi sớm (trước khi chạy pipeline) nếu chưa cài thư viện OCR."""
    if importlib.util.find_spec(PKG) is None:
        raise OcrError(HINT)


class OcrEngine:
    """Nạp model một lần (mất vài giây), dùng lại cho mọi trang."""

    def __init__(self) -> None:
        try:
            from rapidocr_onnxruntime import RapidOCR
        except ImportError as exc:
            raise OcrError(HINT) from exc
        self.rapid = RapidOCR()

    def read(self, image: bytes) -> list[Box]:
        """Ảnh PNG -> các khung chữ (chưa sắp xếp)."""
        result, _ = self.rapid(image, use_cls=False)
        return [toBox(pts, text, score) for pts, text, score in result or []]
