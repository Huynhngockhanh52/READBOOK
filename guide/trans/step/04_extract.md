# Bước 4: Bước 2 của pipeline, trích text

> Đã đổi ở [bước 10](10_optimize.md): PDF chỉ dùng pymupdf, `--ocr` dùng module `translate/ocr` (RapidOCR) thay cho Tesseract.

## PDF: `translate/pdf/extract.py`

- `readPdf`: mặc định dùng PyMuPDF `get_text("blocks")`, block được sắp theo cột (`sortBlocks`, `-c 2` cho sách 2 cột). `--ocr` dùng Tesseract. Không có PyMuPDF thì dùng pdfplumber.
- Các trang nối bằng một dòng trống → `getParas` → `packBlocks(limit)` → `makeText` → ghi một lần.
- Bản cũ làm việc này ở 2 nơi: `book_pdf2text.py` ghi text thô, rồi `pipeline.splitTexts` đọc lại và ghi đè. Bước gom khối chạy lại trên mọi file ở mọi lần chạy. Bản mới làm một lần khi tạo file.
- Để file ra giống hệt bản cũ, text được chuẩn hóa xuống dòng như khi đi qua một lần ghi rồi đọc file văn bản trên Windows (`\r\n` → `\n`, `\r` đứng riêng → `\n`).
- `pytesseract` chỉ được import khi dùng `--ocr`. Bản cũ import ngay khi chạy, nên máy không cài Tesseract cũng bị ảnh hưởng.
- Bỏ `tqdm`; mỗi chương in một dòng.

## EPUB: `translate/epub/extract.py`

- Chuyển nguyên phần chuyển XHTML sang Markdown của bản cũ: heading (chuẩn hóa cấp theo heading đầu tiên và class `sect1`, `chapter`…), danh sách lồng nhau, bảng, code (giữ ngôn ngữ), trích dẫn, note/tip/warning, hình, `math`/`svg`.
- `packBlocks(limit, carry=True)`: heading đứng cuối khối được chuyển sang khối sau.
- Thống kê ghi vào mục `text` trong `manifest.json`, kèm `text_conversion` (giống bản cũ).

## Kết quả

Text của 12 chương PDF và 12 chương EPUB giống từng byte với mốc đối chiếu.
