# Bước 9: Tài liệu

| File | Nội dung |
|---|---|
| `README.md` | Giới thiệu, sơ đồ 4 bước, cài đặt, chạy nhanh, cấu trúc thư mục |
| `guide/trans/usage.md` | Quy trình cho sách mới, toàn bộ tham số, quy tắc bỏ qua/ghi đè, lưu tiến độ, hết quota, `book_task`, log, công cụ phụ, test |
| `guide/trans/config.md` | Cách điền `pdf_splits`, `epub_splits`, `classification`, `env.py`; dùng `--init`; prompt và template |
| `guide/zother/step00…step09_*.md`, `guide/trans/step/03-08` | Nhật ký xây dựng (các file này; bước chung ở `zother/`, bước của phần dịch ở `trans/step/`) |
| `guide/trans/references/`, `guide/slide/references/` | Đặc tả gốc dùng để sinh code ban đầu (đường dẫn đã được cập nhật) |
| `docs/epub_architecture.md` | Cấu trúc EPUB (giữ nguyên, sửa đường dẫn) |

## Việc còn lại (giai đoạn 2: slide)

> Đã làm ở [bước 11](../slide/step/11_slide.md).

- Chuyển `slide/summary.py`, `sum2slide.py` sang dùng `utils/llm.py` (bỏ bản `getExe/runProc/parse*` thứ 2 và thứ 3) và `utils/chunk.py`.
- CLI slide đang chạy trong thư mục gốc project (`cwd = getRoot()`), nên có cùng rủi ro nạp `CLAUDE.md` mà bước dịch đã sửa.
- `slide/utils/` trùng tên với `src/code/utils/`; đổi tên khi gộp vào.
- Thông báo hết quota cho slide, giống bước 3.
