# 8. Theo dấu một thao tác qua từng file

![Sơ đồ tuần tự](images/so-do/06-mot-thao-tac.svg)

Ví dụ: bạn mở *Malware Data Science* (id 174) và bấm **Đang đọc**. Dưới đây là đường đi chính xác qua code.

### 1–2. Trình duyệt: `components/detail.js`

Nút được tạo trong `readView()`:

```js
h("button", {
  "data-status": value, "aria-pressed": String(book.status === value),
  onClick: () => save(book, { status: value }, `Đã đánh dấu “${label}”`),
}, label)
```

Bấm thì `save()` chạy:

```js
async function save(book, changes, message) {
  replaceBook(await api.updateBook(book.id, changes));   // chờ máy chủ trả về
  toast(message);
}
```

### 3. `js/api.js`

`api.updateBook(174, {status: "dang_doc"})` gọi `request("PATCH", "/api/books/174", body)`, dùng `fetch` gửi JSON. Nếu mã trả về không phải 2xx, hàm ném `Error(detail)` để `save()` hiện thông báo đỏ.

### 4. Máy chủ: `api/app.py` rồi `api/routes.py`

- Middleware `only_local_pages_may_change_data`: header `Origin` là `http://127.0.0.1:8765`, hợp lệ nên cho qua.
- FastAPI đối chiếu thân yêu cầu với `schemas.BookUpdate`: `status = "dang_doc"` nằm trong 3 giá trị cho phép. Nếu gửi `"abc"`, nó tự trả 422 và dừng ở đây.
- Hàm route:
  ```python
  @router.patch("/books/{book_id}", response_model=BookOut)
  def update_book(book_id: int, body: BookUpdate, con = Depends(get_con)):
      changes = book_service.BookChanges(**body.model_dump(exclude_unset=True))
      return book_service.update_book(con, book_id, changes)
  ```
  `exclude_unset=True`: chỉ những trường trình duyệt thật sự gửi mới được đưa vào, nên `note`, `tags`… giữ nguyên.

### 5. Nghiệp vụ: `services/books.py` → `update_book()`

- `get_book()` kiểm tra cuốn 174 có tồn tại.
- `status` hợp lệ, nên `values = {"status": "dang_doc"}`.
- Không sửa nội dung (tóm tắt, lĩnh vực, tag), nên **không** đổi `meta_by`.
- Ghi trong `transaction(con)`.

### 6–7. Truy cập dữ liệu: `repositories/books.py` → `update()`

```sql
UPDATE books SET status = ?, updated_at = datetime('now', 'localtime') WHERE id = ?
```

`update()` chỉ nhận cột trong `EDITABLE_COLUMNS`, nên dù tầng trên có lỗi cũng không ghi được vào cột lạ.

### 8–10. Trả kết quả ngược lên

- `services/books.update_book()` đọc lại cuốn sách qua `get_book()` → `books_repo.get_for_api()`.
- Route trả dict đó; FastAPI kiểm tra lại theo `BookOut` rồi gửi JSON về.
- `api.js` trả object sách cho `save()`.

### 11. Vẽ lại: `store.js` → `main.js` → các component

- `replaceBook(book)` thay cuốn cũ trong `state.books` bằng bản mới (đã qua `decorate()`) và gọi `setState()`.
- `render()` vẽ lại:
  - card trong danh sách (`results.js` → `card()`): bên phải hiện badge *Đang đọc*; `coverEl()` thấy `status === "dang_doc"` nên thêm `<span class="ribbon">`, tức dải bookmark màu cam trên cover;
  - dải stats ở đầu trang: số "đang đọc" tăng 1 (`statsOf()`);
  - book dialog: nút "Đang đọc" sáng màu cam;
  - filter "Mọi trạng thái → Đang đọc" giờ đếm thêm cuốn này.
- `toast("Đã đánh dấu “Đang đọc”")` hiện 3 giây ở cuối màn hình.

![Book dialog: status nằm ở cột trái](images/man-hinh/03-chi-tiet-sach.png)

Từ khi có tài khoản, route PATCH khai báo `user = Depends(needAdmin)`: viewer gửi request này sẽ nhận 403 ngay ở bước 4 (trang 10).

---

**Nhận xét:** mọi thao tác ghi khác đều đi đúng đường này: lưu ghi chú, sửa lĩnh vực, sửa tag, sửa tóm tắt. Chỉ khác ở trường được gửi và ở phần kiểm tra trong `services/books.update_book()`.
