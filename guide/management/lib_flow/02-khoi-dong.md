# 2. Khởi động app

![Các bước khởi động](images/so-do/02-khoi-dong.svg)

## Bước 1: `KAHs_lib.bat`

File batch này làm bốn việc:

1. `cd /d "%~dp0"`: chuyển vào đúng thư mục `READBOOK`, dù bạn bấm từ đâu.
2. Nếu chưa có `.venv\Scripts\python.exe`, nó tạo môi trường ảo bằng `python -m venv .venv` rồi cài thư viện bằng `pip install -r requirements.txt`. Việc này chỉ xảy ra ở lần chạy đầu tiên.
3. Nếu chưa có `.venv\Lib\site-packageseadbook.pth`, ghi vào đó đường dẫn `READBOOK\src\code`. Nhờ vậy Python của `.venv` tìm thấy các gói `app`, `management`, `translate`, `utils` từ bất kỳ thư mục nào.
4. Chạy `.venv\Scripts\python.exe -m app serve`. Nếu có lỗi, cửa sổ dừng lại (`pause`) để bạn đọc được thông báo.

Môi trường ảo giữ các thư viện của app tách khỏi Python chung của máy, nên cài hay gỡ thứ khác không làm hỏng app.

## Bước 2: `python -m app` → `cli.py`

- `src/code/app/__main__.py` chỉ gọi `cli.main()`.
- `cli.main()` dùng `argparse` để đọc lệnh. Không ghi lệnh nào thì mặc định là `serve`.

| Lệnh | Hàm | Làm gì |
|------|-----|--------|
| `serve` | `cmd_serve()` | mở thư viện (bước 3–7 bên dưới) |
| `sync` | `cmd_sync()` | chỉ quét lại, không mở web |
| `import-meta FILE` | `cmd_import()` | nhập tóm tắt từ JSON (trang 9) |
| `export-meta FILE` | `cmd_export()` | xuất toàn bộ dữ liệu ra JSON |

## Bước 3: đã có bản đang chạy chưa?

`_port_in_use(host, port)` thử kết nối tới `127.0.0.1:8765`. Nếu cổng đã bận, tức thư viện đang mở ở một cửa sổ khác, app chỉ mở trình duyệt tới bản đó rồi thoát. Nhờ vậy bấm đúp hai lần không sinh ra hai máy chủ.

## Bước 4: mở cơ sở dữ liệu

```python
with connect(settings.db_path) as con:      # src/code/app/db/connection.py
```

- `load_settings()` (`config.py`) đọc `config/app.toml` để biết các đường dẫn và cổng: sách ở `BOOKS`, log lịch sử ở `data\management\history`, dữ liệu ở `library\data`, giao diện ở `library\web`, `host = "0.0.0.0"` (mở LAN), cổng 8765.
  - Đường dẫn tương đối trong file được tính từ folder READBOOK.
  - Biến môi trường `READBOOK_SOURCES`, `READBOOK_DATA`… ghi đè giá trị trong file (test dùng cách này).
- `connect()` mở `data/library.db`, bật khoá ngoại (`PRAGMA foreign_keys`), rồi gọi `migrate()`.
- `migrate()` đọc số phiên bản trong file (`PRAGMA user_version`). Nếu DB mới tinh (phiên bản 0), nó chạy `schema.sql` để tạo bảng và nâng lên phiên bản 1. Chi tiết ở trang 5.

## Bước 5: chuẩn bị dữ liệu, `services/startup.prepare()`

```python
def prepare(con, settings, log):
    taxonomy.seed(con, settings.taxonomy_file)     # 5a
    scanner.sync(con, settings, log)               # 5b
    classifier.classify_unassigned(con)            # 5c
```

| Bước | Hàm | Kết quả | Trang |
|------|-----|---------|-------|
| 5a | `taxonomy.seed()` | lĩnh vực mới trong `taxonomy.txt` được thêm vào bảng `fields` | 4 |
| 5b | `scanner.sync()` | sách mới thêm vào, file mất bị xoá khỏi DB, cuốn chưa có bìa được tạo bìa | 3 |
| 5c | `classifier.classify_unassigned()` | cuốn chưa có lĩnh vực được gợi ý (đánh dấu "chưa duyệt") | 4 |

Hàm `log` in tiến độ ra cửa sổ đen, ví dụ `Đang tạo bìa 50/281…`. Lần đầu mất khoảng 25 giây cho 281 cuốn; những lần sau gần như tức thì vì chỉ xử lý phần thay đổi.

Nút **Quét lại thư mục** trên web gọi đúng hàm `prepare()` này qua `POST /api/sync`.

## Bước 6: bật máy chủ web

```python
uvicorn.run(create_app(settings), host="127.0.0.1", port=8765)
```

`create_app()` (`api/app.py`) ghép các phần lại:
- các route `/api/...`,
- thư mục `data/covers` ở địa chỉ `/covers/`,
- thư mục `web/` ở địa chỉ `/`.

Chi tiết ở trang 6.

## Bước 7: trình duyệt mở trang

Sau khoảng 1 giây (`threading.Timer`), `webbrowser.open()` mở trang chủ. Trình duyệt tải lần lượt:

1. `index.html`, rồi `css/app.css` và `js/main.js`.
2. `main.js` gọi `api.library()`, tức `GET /api/library`, và nhận một gói JSON gồm toàn bộ sách và cây lĩnh vực.
3. `store.setLibrary()` lưu dữ liệu vào trạng thái, rồi các component vẽ kệ sách (trang 7).

![Trang chủ sau khi khởi động](images/man-hinh/01-trang-chu.png)
