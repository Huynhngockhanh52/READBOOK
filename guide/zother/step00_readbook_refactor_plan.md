# Bước 0: Kế hoạch và mốc đối chiếu

## Vì sao làm lại

Code cũ chạy được nhưng khó bảo trì và khó mở rộng:

- **Lặp code:** khoảng 1.500 dòng bị lặp. Có 3 bản `getExe/runProc/parseCodex`, 2 bản đọc config/classification, 2 file `pipeline_pdf` / `pipeline_epub` gần giống nhau.
- **Lồng tiến trình con:** `book_task` → `pipeline_pdf` → `pipeline.py` → `en2vi` / `md2docx`, chồng 3–4 tầng, mỗi file một tiến trình.
- **Lỗi 1:** tự chạy lại sau quota không bao giờ thành công. Lệnh chạy lại không có `--overwrite`, nên bước tách chương báo "Output đã tồn tại" và dừng.
- **Lỗi 2:** hết quota giữa chương thì `_vi.md` chỉ có một phần. Lần chạy sau thấy file đã tồn tại nên bỏ qua, và bản dịch thiếu đi thẳng sang DOCX.
- **Rủi ro:** AI CLI chạy với thư mục làm việc nằm trong project, nên Claude có thể tự nạp `CLAUDE.md` vào hội thoại dịch.

## Đã thống nhất

- Cấu trúc `src/code/{utils,translate,slide}`, `src/instructions`, `src/assets/templates`. Thư mục `guide/` chứa hướng dẫn, `docs/` chứa tài liệu kỹ thuật.
- `pipeline.py --step 1234`: 1 tách chương, 2 trích text, 3 dịch, 4 DOCX. Chạy theo từng bước.
- Bỏ qua phần đã xong. `--overwrite` chỉ áp dụng cho các bước trong `--step`.
- Bước 3 lưu tiến độ sau từng phiên. Hết quota thì in thông báo và thoát mã 75, người dùng tự chạy lại; không còn tự hẹn giờ chạy lại.
- Log `logs/s1..s4.log`, mỗi chương một dòng.
- Có `-v` (bảng trạng thái) và `--init` (gợi ý config). Giữ `config/env_split.py` và `config/env.py` đúng định dạng cũ.
- Làm phần dịch trước; phần slide để giai đoạn 2.
- Giữ nguyên cách đặt tên file trong `data/` để dùng tiếp dữ liệu cũ.

## Đã làm

1. `git branch old`: giữ toàn bộ code cũ ở nhánh `old`, phần sửa làm trực tiếp trên `main`.
2. Chạy code cũ cho 2 sách để có mốc đối chiếu (bước 1, 2, 4; không gọi AI), ghi vào thư mục tạm `base/`:
   - PDF `Prompt_Engineering_for_LLM`: `pdf_split.py -o base/pdf/part`, `book_pdf2text.py`, `pipeline.splitTexts`, `md2docx.py` trên các `_vi.md` có sẵn.
   - EPUB `Context_Engineering_with_DSPy`: `epub_split.py`, `book_epub2text.py`, `md2docx.py`.
   - Kết quả: 12 + 12 chương, 73 file.
