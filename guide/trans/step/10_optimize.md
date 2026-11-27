# Bước 10: Tối ưu sau khi refactor

Đọc lại toàn bộ phần dịch, bỏ phần thừa, gộp phần trùng, đơn giản hóa bước 3 và thêm OCR.

## 1. Bước 3: lỗi thì dịch lại cả chương

Bỏ cơ chế lưu tiến độ theo phiên (`.part`, `.state.json`, nối lại hội thoại cũ). Một chương thường chỉ 1–4 phiên, nên dịch lại cả chương khi lỗi là đủ và đơn giản hơn nhiều.

- `transPart` dịch mọi phiên trong một hội thoại, giữ kết quả trong bộ nhớ, **đủ phiên mới ghi `_vi.md` một lần** (`writeAtomic`). Lỗi, hết quota hay Ctrl+C thì không có file, lần sau dịch lại từ phiên 1.
- `--overwrite` không xóa bản dịch cũ trước: dịch lại thất bại thì bản cũ vẫn còn.
- Backend tạo một lần cho cả bước. Mỗi chương gọi `start()` để mở hội thoại mới.
- Log: `[03] xong | 2 phiên | VI/EN 1.06 | 6m12s`, `[04] dừng ở phiên 2/3: hết quota, lần sau dịch lại cả chương`.
- Bỏ: `sidePaths`, `progress`, `pickStart`, `shortId`, `appendMd`, `Backend.attach`, `can_attach`, trạng thái "dở" ở `-v` và dòng "Đang dở" khi hết quota.

## 2. Prompt: bỏ lượt gọi thừa

Trước đây, mỗi chương gọi model một lần chỉ để gửi prompt. Prompt kết thúc bằng `## Nội dung cần dịch như sau:` mà không có nội dung, nên lượt này phí.

- `en2vi_prompt.md` kết thúc bằng `<van_ban>{CONTENT}</van_ban>`: tin đầu của hội thoại là prompt kèm phiên 1.
- `en2vi_next.md` (mới): mẫu ngắn cho phiên 2 trở đi trong cùng hội thoại, và cho Gemini sau khi mở chat mới.
- Thẻ `<van_ban>`: để model không làm theo các câu lệnh mẫu có trong sách về prompt. `stripTag` bỏ thẻ nếu model chép vào bản dịch.
- `Backend.start()` không còn gọi model, `initPrompt` bị bỏ. Mỗi chương bớt 1 lượt gọi (chương 1 phiên: từ 2 lượt còn 1).

## 3. Gộp code trùng, xóa code thừa

| Chỗ | Thay đổi |
|---|---|
| `utils/llm.py` | `CodexCli` và `ClaudeCli` dùng chung lớp `CliBackend` (`send`/`start`); mỗi lớp con chỉ còn `args()` và hàm `parse` |
| `utils/runlog.py` | `eachPart`: vòng lặp chung "đã có → bỏ qua; thiếu đầu vào → chưa; còn lại → làm và ghi log", dùng cho bước 1 PDF, bước 2 PDF/EPUB, bước 4. `skipNote` dùng chung cho cả bước 3 và bước 1 EPUB. Bỏ `count()` (không dùng). |
| `translate/epub/common.py` (mới) | `localName`, `nodeText`, `parseXml`, `EpubError`, namespace: trước đây chép ở cả `split.py` và `extract.py`. `SplitError`/`ExtractError` của EPUB gộp thành `EpubError`. |
| `utils/chunk.py` | `planSess` = `packBlocks(..., sep=JOIN_SEP)` vì hai thuật toán giống nhau; `packBlocks` cộng dồn độ dài thay vì tính lại mỗi vòng. Bỏ `SessPlan`, `joinBlocks`, `packSize`. Test so với thuật toán cũ trên 600 ca ngẫu nhiên. |
| `translate/pipeline.py` | `stepOut`/`stepIn`: một bảng "bước → file", thay `stepInput` và `cell`. `checkInputs` chỉ đòi đầu vào cho chương còn phải làm. |
| `md2docx.py`, `epub/*` | Bỏ `loadDeps`/`getEtree`: các thư viện bắt buộc được nhập ở đầu file. Chỉ OCR còn nhập lúc chạy. |
| `tools/` | `listChapters` dùng chung cho `docx2pdf` và `merge_pdf`; docstring tiếng Việt; lỗi in `[LỖI]` |

## 4. PDF chỉ dùng pymupdf

- Bước 1 cắt trang bằng `insert_pdf` (trước dùng PyPDF2). File part mới nhỏ hơn một chút; text trích ra giống hệt.
- Bước 2 bỏ nhánh dự phòng pdfplumber, nhánh này không bao giờ chạy. Đoạn mô phỏng xuống dòng kiểu Windows được viết gọn thành `fixNewline`; đã kiểm tra giống cách cũ trên 200.000 chuỗi ngẫu nhiên.
- `merge_pdf` dùng pymupdf + `writeAtomic`.
- `requirements.txt` bỏ PyPDF2, pdfplumber, pytesseract.
- Chương không có chữ nào: báo lỗi `có thể là PDF ảnh: chạy lại với --ocr` và **không ghi file text rỗng**, nên lần sau không cần `--overwrite`. Chương rất ít chữ (dưới 50 ký tự/trang): vẫn ghi nhưng log nhắc thử `--ocr`.

## 5. OCR: `translate/ocr/`

- `engine.py`: `OcrEngine` bọc RapidOCR (`rapidocr_onnxruntime` 1.4.4, model PP-OCRv4 khoảng 16 MB nằm sẵn trong gói pip, chạy CPU). `checkOcr()` báo thiếu thư viện trước khi chạy.
- `layout.py`: khung chữ → dòng (tâm khung nằm trong chiều cao dòng) → đoạn (cách xa hơn 0.6 chiều cao dòng, hoặc dòng trên kết thúc trước 80% bề rộng cột) → theo cột (`-c`).
- `reader.py`: vẽ trang ở 150 DPI rồi OCR.
- Model chỉ được nạp khi có chương cần OCR (mất khoảng 8 giây).
- Cài riêng: `requirements-ocr.txt`.

Đo thử: lấy 6 trang chương 01 của *Prompt Engineering for LLMs*, vẽ thành PDF chỉ có ảnh (150 DPI), OCR rồi so với lớp chữ gốc.

| DPI | Giây/trang | Ký tự đúng | Từ đúng |
|---|---|---|---|
| 100 | 4.6 | 97.4% | 92.5% |
| 130 | 5.3 | 97.5% | 89.0% |
| 150 | 6.0 | 97.5% | 93.4% |
| 200 | 6.5 | 97.4% | 90.0% |

Lỗi chính là mất dấu cách giữa các từ (model PP-OCRv4 bản Trung–Anh). Muốn tốt hơn thì cần model tiếng Anh riêng, phải tải thêm, nên chưa dùng.

## Kiểm tra

- 41 test đạt, gồm test mới cho:
  - luồng prompt của codex/claude/gemini/stateless;
  - hết quota hoặc lỗi giữa chương (không có file, lần sau dịch lại cả chương);
  - `--overwrite` giữ bản cũ khi thất bại;
  - `eachPart`;
  - phần xếp dòng của OCR.
- So với kết quả code cũ (thư mục tạm): 24/24 chương có text và DOCX giống hệt. File part PDF so theo text từng trang.
- Kịch bản dòng lệnh với model giả: bỏ qua khi chạy lại, `--part`/`--overwrite`, tham số sai, thiếu đầu vào, hết quota ở chương 05 rồi chạy lại, `--ocr` cho EPUB, `--ocr` khi chưa cài thư viện.
- OCR thật trong venv riêng: `pipeline.py --step 2 --part 01 --ocr -v` với part là PDF ảnh 6 trang, mất 34 giây, độ tin cậy 0.98.
- Phần dịch: từ 3.716 xuống 3.521 dòng, đã gồm 164 dòng OCR mới.
