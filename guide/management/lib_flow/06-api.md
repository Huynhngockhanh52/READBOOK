# 6. API: cầu nối giữa trình duyệt và Python

Trang này giải thích các file:
- `api/app.py`
- `api/routes.py`
- `api/schemas.py`
- `services/books.py`
- `services/opener.py`

Khi thư viện đang chạy, mở `http://127.0.0.1:8765/api/docs` để xem và thử mọi API ngay trên trình duyệt. Trang này do FastAPI tự sinh.

## Các địa chỉ (`api/routes.py`)

| Phương thức | Địa chỉ | Hàm route | Gọi xuống | Dùng khi |
|-------------|---------|-----------|-----------|----------|
| GET | `/api/library` | `library()` | `books_repo.list_for_api()`, `fields_repo.list_all()`, `links_repo.listLinks()`, `paths.branchMap()`, `workspace.allOut()` | trang vừa mở: lấy toàn bộ sách, cây lĩnh vực, mũi tên lộ trình nhánh và các lộ trình riêng |
| GET | `/api/books/{id}` | `get_book()` | `book_service.get_book()` | lấy một cuốn |
| PATCH | `/api/books/{id}` | `update_book()` | `book_service.update_book()` | đổi trạng thái, ghi chú, đánh dấu (`marks`), lĩnh vực, tag, tóm tắt, cấp độ. `marks` không tính là sửa nội dung nên không đặt `meta_by = 'ban'`. `source` (`claude` / `duyet` / `ban`) đổi nhãn nguồn qua `setSource()`: đặt `meta_by`, `reviewed` và viết lại dòng `by:` / `reviewed:` ở đầu file `.md` (`summary.setFrontMatter()`), nội dung giữ nguyên |
| POST | `/api/books/{id}/open` | `open_book()` | `book_service.open_book()` | nút **Mở PDF** / **Mở EPUB** |
| POST | `/api/sync` | `sync()` | `startup.prepare()` | nút **Quét lại thư mục** |
| GET | `/api/admin/overview` | `overview()` | `paths.branchList()`, `JobRunner.snapshot()` | mở trang Quản trị: số liệu, file trong `BOOKS/adds`, các nhánh, job đang chạy |
| GET | `/api/admin/jobs` | `job_status()` | `JobRunner.snapshot()` | trang Quản trị poll tiến độ mỗi 1,5 giây |
| POST | `/api/admin/jobs` | `start_job()` | `JobRunner.start()` | bấm một thẻ công cụ (`kind`: sync / ingest / summarize / paths) |
| POST | `/api/admin/jobs/stop` | `stop_job()` | `JobRunner.stop()` | nút **Dừng** trong khung Nhật ký |
| POST | `/api/admin/links` | `add_link()` | `paths.addArrow()` | thêm mũi tên lộ trình |
| DELETE | `/api/admin/links/{id}` | `drop_link()` | `paths.dropArrow()` | xoá mũi tên lộ trình |
| POST | `/api/admin/custom-paths` | `create_custom_path()` | `workspace.createPath()` | tạo lộ trình riêng (rỗng, hoặc chép từ một nhánh với `from_field`) |
| PATCH / DELETE | `/api/admin/custom-paths/{id}` | `update_custom_path()` / `delete_custom_path()` | `workspace.updatePath()` / `deletePath()` | đổi tên, ghi chú / xoá lộ trình riêng |
| POST / DELETE | `/api/admin/custom-paths/{id}/books[/{book_id}]` | `add_path_book()` / `remove_path_book()` | `workspace.addBook()` / `removeBook()` | thêm / bỏ sách |
| PUT | `/api/admin/custom-paths/{id}/order` | `order_path_books()` | `workspace.reorder()` | lưu thứ tự sách, cột của từng cuốn (`steps`) và số cột mỗi làn (`columns`) |
| PUT | `/api/admin/branches/{field_id}/layout` | `branch_layout()` | `paths.saveLayout()` | lưu bố cục lộ trình nhánh xếp tay (thứ tự, cột, số cột mỗi làn) |
| POST / DELETE | `/api/admin/custom-paths/{id}/links[/{link_id}]` | `add_path_link()` / `drop_path_link()` | `workspace.addLink()` / `dropLink()` | thêm / xoá mũi tên |

Mọi địa chỉ `/api/admin/*` dùng `needAdmin`, viewer nhận 403. Chi tiết: [trang 13](13-lo-trinh-va-quan-tri.md).

Ngoài `/api`, `create_app()` còn phục vụ:
- `/covers/…`: ảnh trong `data/covers`.
- `/`: mọi file trong `web/` (`index.html`, CSS, JS).

### Kết nối cơ sở dữ liệu theo từng yêu cầu

```python
def get_con(request):
    con = request.app.state.connect()   # mở
    try:
        yield con                        # route dùng
    finally:
        con.close()                      # luôn đóng, kể cả khi lỗi
```

Mỗi route khai báo `con = Depends(get_con)`, và FastAPI tự gọi hàm này. Cách làm này tránh việc nhiều yêu cầu dùng chung một kết nối.

## Kiểm tra dữ liệu vào/ra (`api/schemas.py`)

FastAPI dùng các lớp Pydantic để tự kiểm tra và tự trả lỗi 422 nếu dữ liệu sai.

| Lớp | Dùng cho | Kiểm tra gì |
|-----|----------|-------------|
| `BookUpdate` | thân của PATCH | `status` chỉ được là 3 giá trị; `field_ids` tối đa 5; ghi chú, tóm tắt tối đa 5000 ký tự; tối đa 30 tag. Trường nào không gửi thì không đổi (`exclude_unset`). |
| `OpenRequest` | thân của POST open | `format` là `pdf` hoặc `epub` |
| `BookOut`, `FileOut`, `FieldOut`, `LibraryOut` | dữ liệu trả về | đúng hình dạng mà `web/js` mong đợi |
| `SyncResult`, `OpenResult` | kết quả quét / mở | |

## Nghiệp vụ một cuốn sách (`services/books.py`)

| Hàm | Làm gì |
|-----|--------|
| `get_book(con, id)` | Trả dict của cuốn sách; không có thì `NotFound` (thành lỗi 404). |
| `update_book(con, id, BookChanges)` | (1) Kiểm tra trạng thái hợp lệ.<br>(2) Kiểm tra số lĩnh vực (≤ 5) và id lĩnh vực có thật.<br>(3) Nếu sửa nội dung (tóm tắt, lĩnh vực, tag) thì đặt `meta_by = "ban"`, để lần nhập JSON sau không ghi đè chỗ bạn đã sửa.<br>(4) Ghi tất cả trong một `transaction()`, rồi trả bản mới nhất. |
| `open_book(con, settings, id, fmt)` | Tìm tên file của định dạng được yêu cầu, kiểm tra file còn trên đĩa, rồi gọi `opener.open_with_default_app()`. Hàm này dùng `os.startfile` trên Windows, tức mở như khi bạn bấm đúp file. Đường dẫn luôn lấy từ cơ sở dữ liệu, không bao giờ lấy từ trình duyệt gửi lên. |

## Lỗi hiển thị cho người dùng

`errors.py` có hai loại lỗi. `create_app()` đăng ký cách đổi chúng thành phản hồi HTTP:

| Lỗi Python | Mã HTTP | Ví dụ |
|------------|---------|-------|
| `NotFound` | 404 | "Không có sách #9999" |
| `InvalidInput` | 422 | "Một cuốn tối đa 5 lĩnh vực", "Cuốn này không có bản EPUB" |

Trình duyệt (`api.js` → `request()`) đọc trường `detail` và hiện nó trong thông báo đỏ.

## An toàn: chỉ trang thư viện được sửa dữ liệu

Máy chủ chỉ nghe ở `127.0.0.1`, nên máy khác không vào được. Nhưng một trang web lạ mở trong cùng trình duyệt vẫn có thể thử gửi yêu cầu tới `127.0.0.1:8765`. Middleware `only_local_pages_may_change_data` trong `app.py` chặn trường hợp này:

- Với mọi yêu cầu không phải GET, nó đọc header `Origin`.
- Tên máy trong đó không phải `127.0.0.1` hay `localhost` → trả 403.
- Test `test_other_websites_cannot_change_data` kiểm tra điều này.
