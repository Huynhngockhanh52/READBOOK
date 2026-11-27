# 9. Tóm tắt từ JSON, lệnh dòng lệnh và kiểm thử

## Tóm tắt do Claude viết: `services/metadata.py`

Tóm tắt không được viết thẳng vào cơ sở dữ liệu mà qua một file JSON trong `data/meta/`. Lợi ích:
- file JSON đọc được bằng mắt, sửa được bằng tay;
- là bản lưu trữ: xoá `library.db` rồi nhập lại vẫn còn đủ tóm tắt;
- Claude làm theo từng đợt, mỗi đợt một file (`001-mau-10-cuon.json`, `002-...`).

Định dạng:

```json
{
  "version": 1,
  "books": [
    {
      "stem": "Malware Data Science (2018)",
      "fields": ["Malware & Reverse Engineering/Malware Analysis",
                 "AI Security/AI for Cybersecurity/Defensive AI"],
      "tags": ["Machine learning", "Python"],
      "summary": "Sách nói về…",
      "learn": "Đọc xong bạn sẽ…"
    }
  ]
}
```

`stem` là tên file bỏ đuôi; `fields` là đường dẫn lĩnh vực ngăn cách bằng `/`, phải có sẵn trong cây.

### `import_file(con, path, overwrite_edited=False)`

Với mỗi cuốn trong file:

1. `books_repo.find_by_stem()`. Không thấy thì ghi vào `unknown_books` (thường do tên file đã đổi).
2. Nếu `meta_by == "ban"` (bạn đã tự sửa trong app) và không có `--force` thì **bỏ qua**, ghi vào `skipped_edited`.
3. Đổi từng đường dẫn lĩnh vực thành id (`fields_repo.id_by_path()`). Đường dẫn không có trong cây thì ghi vào `unknown_fields`.
4. `set_fields()`, `set_tags()`, rồi `update(summary, learn, meta_by)`. `meta_by` mặc định là `"claude"`.
5. Nếu cuốn trong file có thêm `status`, `note`, `fields_auto`, `meta_by` (file sao lưu do `export_all` tạo ra), các giá trị đó cũng được khôi phục.

Toàn bộ file được nhập trong một `transaction()`: lỗi ở cuốn thứ 7 thì cả file không được ghi.

### `export_all(con, path)`

Ghi mọi cuốn ra một file JSON, gồm:
- lĩnh vực, tag, tóm tắt;
- người viết (`meta_by`), lĩnh vực đã duyệt chưa (`fields_auto`);
- trạng thái đọc và ghi chú.

Đó là mọi thứ sẽ mất nếu mất `library.db`. Nhập file này bằng `import-meta` là khôi phục đủ; test `test_export_then_import_restores_everything` kiểm tra điều đó.

## Lệnh dòng lệnh (`cli.py`)

Chạy trong folder `READBOOK`:

```
.venv\Scripts\python -m app                     mở thư viện (giống double-click KAHs_lib.bat)
.venv\Scripts\python -m app serve --no-browser  mở nhưng không tự bật browser
.venv\Scripts\python -m app sync                quét lại BOOKS, cover, mục lục, nhập summaries/*.md
.venv\Scripts\python -m app summarize [...]     viết summary bằng LLM (trang 11)
.venv\Scripts\python -m app set-admin admin     tạo admin hoặc đổi mật khẩu (trang 10)
.venv\Scripts\python -m app export-meta data\management\backup\thu-vien.json
.venv\Scripts\python -m app import-meta data\management\backup\thu-vien.json [--force]
```

## Kiểm thử tự động (`tests/management/`)

```
.venv\Scripts\python -m pip install -r requirements-dev.txt   # một lần
.venv\Scripts\python -m pytest                               # cả READBOOK
.venv\Scripts\python -m pytest tests/management tests/app   # chỉ Management và phần dùng chung
```

Kết quả hiện tại: **45 test của library đạt** (cả project: 88 test), chạy khoảng 6 giây.

### `tests/management/conftest.py`: thư viện giả để thử

Mỗi test có một thư mục tạm riêng (`tmp_path`), không đụng tới sách thật. Trong đó có:

| Fixture / hàm | Tạo ra |
|---------------|--------|
| `make_pdf(path)` | PDF 2 trang, vẽ bằng PyMuPDF |
| `make_epub(path)` | EPUB tối giản có khai báo ảnh bìa (`cover-image`) |
| `settings` | `sources/` gồm *Black Hat Bash (2024)* bản PDF và EPUB, *Malware Data Science (2018)*, *Agent Memory (2026)_non*; `data/taxonomy.txt` nhỏ 16 lĩnh vực (tiếng Anh, có dòng nhóm) |
| `con` | kết nối tới `library.db` tạm |

### Các nhóm test

| File | Kiểm tra |
|------|----------|
| `test_config.py` | File cấu hình đặt được đường dẫn sách, data và cổng; đường dẫn tương đối tính từ READBOOK; biến môi trường ghi đè file; thiếu file thì dùng mặc định. |
| `test_auth.py` | Mật khẩu được băm; chỉ một admin; đăng ký luôn ra viewer; sai mật khẩu bị từ chối; chưa đăng nhập thì 401; viewer xem được nhưng mở file, sửa, rescan đều bị 403; admin sửa được; logout huỷ phiên. |
| `test_summary.py` | Đọc đúng câu trả lời Markdown của model; `runSummary` (model giả) ghi file `.md` và nhập vào DB; sửa file `.md` thì được nhập lại, sửa trên web thì được ghi ngược ra file; không bao giờ tóm tắt lại cuốn admin đã sửa; mục lục và số trang. |
| `test_naming.py` | Tách tên, năm, nhãn cho 6 kiểu tên file: có nhãn, `MEAP`, `_non`, `_thamkhao`, không có năm. |
| `test_rules.py` | Cơ sở dữ liệu từ chối lĩnh vực thứ 6; từ chối cấp thứ 4; từ chối cấp sai. `taxonomy.txt` sâu 4 cấp hay nhảy cóc cấp bị báo lỗi. Nạp cây hai lần không nhân đôi. |
| `test_scanner.py` | PDF và EPUB cùng tên thành **một** cuốn; mọi cuốn đều có bìa; xoá file thì cuốn bị ẩn; gợi ý lĩnh vực đánh dấu "chưa duyệt"; không gợi ý hai lĩnh vực cùng nhánh. |
| `test_metadata.py` | Nhập JSON điền tóm tắt, lĩnh vực, tag; báo sách không tìm thấy; **không ghi đè** cuốn bạn đã sửa; xuất rồi xoá DB rồi nhập lại thì khôi phục đủ trạng thái, ghi chú, tag, tóm tắt. |
| `test_api.py` | `/api/library` trả đủ dữ liệu; PATCH đổi trạng thái, ghi chú, lĩnh vực và đặt `meta_by = "ban"`; gửi 6 lĩnh vực bị từ chối (422); mở đúng định dạng được yêu cầu (hàm mở file được thay bằng hàm giả nên không có cửa sổ nào bật lên); trang web lạ bị chặn (403); trang chủ và ảnh bìa được phục vụ; sách không tồn tại trả 404. |

**Thói quen nên giữ:** mỗi khi sửa một quy tắc, thêm hoặc sửa test tương ứng trước, rồi chạy `pytest` để chắc không làm hỏng phần khác.
