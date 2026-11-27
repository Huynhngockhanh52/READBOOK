"""OCR cho PDF toàn ảnh (bản scan); chỉ dùng khi chạy pipeline với --ocr.

Dùng RapidOCR (gói rapidocr_onnxruntime): model có sẵn trong gói pip, chạy
bằng CPU, không cần cài Tesseract. Cài: pip install -r requirements-ocr.txt

    engine.py   nạp model, ảnh -> khung chữ
    layout.py   khung chữ -> dòng -> đoạn (theo cột)
    reader.py   PDF -> ảnh từng trang -> text
"""

from translate.ocr.engine import OcrEngine, OcrError, checkOcr
from translate.ocr.reader import ocrPdf

__all__ = ["OcrEngine", "OcrError", "checkOcr", "ocrPdf"]
