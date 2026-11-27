# Bước 3: Bước 1 của pipeline, tách chương

## PDF: `translate/pdf/split.py`

- `splitPdf(book, keys, overwrite, log)`: mở PDF một lần, rồi với từng chương:
  - Đã có `part/Sách_<khóa>.pdf` và không `--overwrite`: ghi `đã có` (thêm `(sách gốc mới hơn)` nếu sách gốc được sửa sau).
  - Chưa có: kiểm tra khoảng trang, cắt vào bộ nhớ, đọc lại kiểm tra số trang, rồi `writeAtomic`.
- Khoảng trang sai chỉ làm lỗi chương đó, không dừng cả sách.
- Khác bản cũ: không còn báo "Output đã tồn tại" mà bỏ qua chương đã có. Đây là nguyên nhân lỗi 1.

## EPUB: `translate/epub/split.py`

- Giữ nguyên phần đọc EPUB của bản cũ: `container.xml` → OPF → manifest/spine; mục lục lấy từ nav (EPUB 3) hoặc NCX (EPUB 2). Chặn đường dẫn thoát khỏi file zip và file quá 50 MB.
- `mergeXhtml`: ghép `<body>` của các mục spine thành một XHTML, mỗi mục là một `<section data-spine-index=...>`. Code giữ nguyên để file ra giống hệt bản cũ.
- `manifest.json` luôn được cập nhật, kể cả khi mọi chương được bỏ qua:
  - Đọc manifest cũ, cập nhật mục của các chương đang chạy, giữ các mục `text` / `translation` / `docx` đã có.
  - Sắp xếp theo thứ tự trong config.
  - Nhờ vậy chạy `--part 03` không làm mất thông tin các chương khác.
- `readInfo(src)` dùng lại cho `--init`.

## Kết quả

So với mốc đối chiếu ở bước 0 (đối chiếu đầy đủ ghi ở bước 7):
- PDF: text từng trang của 12 file part giống hệt.
- EPUB: 12 file XHTML giống từng byte. Các mục `source`, `book`, `spine`, `parts` của manifest giống nhau, trừ `source.path` (do lúc test, thư mục gốc là thư mục tạm).
