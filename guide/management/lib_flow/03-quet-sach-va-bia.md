# 3. Quét sách và tạo bìa

![Quét sách và tạo bìa](images/so-do/03-quet-sach-va-bia.svg)

Trang này giải thích các file:
- `services/scanner.py`
- `services/naming.py`
- `services/origins.py`
- `services/covers.py`

## Phần 1: `scanner.sync(con, settings, log)`

Mục tiêu: sau khi chạy, bảng `files` khớp đúng với những gì đang có trong `READBOOK\BOOKS` (thư mục con như `adds/` không được quét).

**Lưới an toàn:** nếu thư mục sách không tồn tại hoặc đang trống mà thư viện vẫn có file (chưa copy sách, sai đường dẫn trong `config/app.toml`), `sync()` **không xoá gì**. Nó trả về `warning`, cửa sổ terminal in cảnh báo và giao diện hiện toast đỏ. Test: `test_empty_book_folder_does_not_wipe_the_library`, `test_missing_book_folder_does_not_wipe_the_library`.

| Bước | Hàm | Làm gì |
|------|-----|--------|
| 1 | `_book_files(folder)` | Liệt kê file `.pdf` và `.epub` trên đĩa, trả về `{tên file viết thường: đường dẫn}`. |
| 2 | `books_repo.all_files(con)` | Lấy mọi dòng trong bảng `files`, cũng theo tên viết thường. |
| 3 | `load_origins()` | Đọc file log đã chép vào `data\management\history` để biết mỗi file từng nằm ở thư mục chủ đề nào (xem dưới). |
| 4 | so sánh hai danh sách | Có trong DB mà mất trên đĩa → `books_repo.delete_file()`. Có trên đĩa mà chưa có trong DB → `_add_file()`. |
| 5 | `books_repo.refresh_missing()` | Cuốn nào không còn file nào thì đặt `missing = 1`. Cuốn đó bị ẩn khỏi kệ nhưng tóm tắt vẫn được giữ, phòng khi file quay lại. |
| 6 | `_ensure_covers()` | Tạo bìa cho các cuốn chưa có (phần 2). |

Cả bước 4 và 5 chạy trong một `transaction()`: nếu lỗi giữa chừng thì không có gì bị ghi dở dang.

Hàm trả về `SyncReport(added, removed, covers, books)`, được in ra cửa sổ đen hoặc hiện thành thông báo trên web.

### `_add_file(con, path, origin)`: thêm một file

1. **Tách tên.** `naming.parse_stem("AI Agents for Offensive Security (2026) (chưa xong)")` trả về `ParsedName(title="AI Agents for Offensive Security", year=2026, marker="chưa xong")`.
   - Biểu thức `_NAME` bắt mẫu `Tên (19xx|20xx)phần còn lại`.
   - Bảng `_MARKERS` đổi ghi chú của bạn thành nhãn dễ đọc: `_thamkhao` thành "tham khảo", `MEAP` giữ nguyên "MEAP"…
2. **Gộp PDF với EPUB.** `books_repo.find_by_stem(stem)` tìm cuốn có cùng tên file bỏ đuôi (`stem`).
   - Nếu đã có, file mới được gắn vào cuốn đó. Đây là lý do "Learning modern Linux (2022).pdf" và ".epub" chung một thẻ.
   - Bìa của cuốn được đặt lại để tạo lại, vì EPUB thường có bìa đẹp hơn.
3. **Tạo cuốn mới** nếu chưa có: `books_repo.create(stem, title, year, marker, origin)`.
4. **Đọc thông tin PDF.** `_pdf_info(path)` mở PDF bằng PyMuPDF, lấy số trang và đếm số chữ ở 12 trang đầu (`TEXT_CHECK_PAGES`). Dưới 500 ký tự (`MIN_TEXT_CHARS`) thì `has_text = 0`, tức bản scan; web sẽ ghi chú điều này.
5. **Ghi file.** `books_repo.add_file()` ghi một dòng vào bảng `files`.

### `origins.load_origins(logs_dir, root_dir)`: sách từng ở đâu?

Trong đợt dọn thư viện, mọi lần di chuyển và đổi tên đều được ghi vào `logs/_log_di_chuyen_*.csv`. Hàm này "phát lại" file log từ đầu đến cuối:

```
E:\BOOKS\HACKING\abc.pdf  →  E:\BOOKS\BOOKS\abc.pdf  →  E:\BOOKS\BOOKS\ABC (2020).pdf
```

Log ghi đường dẫn tuyệt đối từ lúc thư viện còn ở `E:\BOOKS`, nên `config/app.toml` có `log_root = "E:/BOOKS"`. Đây chỉ là dữ liệu lịch sử, app không truy cập ổ đó.

Mỗi dòng log chuyển "vị trí đầu tiên" của file sang vị trí mới. Hết log, ta biết `ABC (2020).pdf` ban đầu ở `HACKING`. Thư mục `BOOKS` sau này được đổi tên thành `sources`, nên hàm cắt tiền tố `E:\BOOKS\BOOKS\`.

Kết quả lưu vào cột `books.origin`, hiện ở cột trái của book dialog ("Thư mục cũ") và được dùng để gợi ý lĩnh vực (trang 4).

## Phần 2: tạo bìa, `covers.make_cover(files, dest)`

`_ensure_covers()` chọn những cuốn cần bìa:
- `cover` là `NULL`: chưa từng tạo, hoặc vừa có thêm định dạng mới.
- `cover` có tên nhưng file ảnh đã mất.

Cuốn có `cover = ""` (đã thử mà không tạo được) thì bỏ qua để không thử lại mãi.

Thứ tự thử trong `make_cover()`:

| Lượt | Hàm | Ghi chú |
|------|-----|---------|
| 1 | `_epub_cover_image(path)` | Mở EPUB như file zip, đọc `META-INF/container.xml`, rồi đọc file OPF. Tìm ảnh khai báo là `cover-image` (EPUB 3), `<meta name="cover">` (EPUB 2), hoặc ảnh có chữ "cover" trong tên. |
| 2 | `_render_first_page(doc, dest)` | Dùng PyMuPDF vẽ trang 1 của PDF hoặc EPUB thành ảnh rộng 360px (`COVER_WIDTH`). |
| kiểm tra | `_is_blank(pix)` | Lấy mẫu khoảng 4000 điểm ảnh. Nếu độ lệch màu trung bình dưới 6 thì coi là trang trắng và thử file khác. |
| lưu | `pix.save(..., jpg_quality=82)` | Lưu thành `data/covers/{id}.jpg`, rồi ghi tên file vào `books.cover`. |

Mọi lỗi (file hỏng, EPUB lạ) được `_try()` nuốt lại để một cuốn hỏng không làm dừng cả lượt quét. Nếu hết cách vẫn không có bìa, giao diện tự vẽ **bìa thay thế**: nền màu theo lĩnh vực, in tên sách lên (`results.js` → `coverEl()`).

Kết quả với thư viện hiện tại: 280/281 cuốn có bìa thật.

![Kệ sách với bìa](images/man-hinh/02-chon-linh-vuc.png)
