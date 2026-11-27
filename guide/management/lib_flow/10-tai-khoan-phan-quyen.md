# 10. Tài khoản và phân quyền

File liên quan:
- `src/code/app/services/auth.py`
- `src/code/app/repositories/users.py`
- `src/code/management/api.py`
- `src/code/app/db/migrate_002.sql`
- `src/code/app/web/js/components/auth.js`

## Hai vai trò

| Vai trò | Ai | Được làm |
|---------|----|----------|
| `admin` | Chỉ **một** tài khoản, tạo bằng dòng lệnh | Mọi thứ: mở file PDF/EPUB, đổi status, viết note, sửa lĩnh vực/tag/summary/cấp độ, rescan |
| `viewer` | Ai cũng tự đăng ký được trên trang web | Chỉ xem danh mục: cover, tên, lĩnh vực, tag, summary, "học được gì", mục lục, số trang. **Không** mở được file, **không** sửa gì, không thấy status và note của admin |
| lớp | Admin tạo ở trang **Account** (`role = 'viewer'` + một dòng `accounts`) | Như viewer, cộng thêm Translate → Đọc và Slide → Xem cho những chương được cấp. Xem mục "Tài khoản lớp" ở cuối trang |

Chưa đăng nhập thì chỉ thấy màn hình đăng nhập/đăng ký. Ảnh bìa (`/covers/...`) cũng cần đăng nhập.

## Tạo hoặc đổi mật khẩu admin

Chạy ở thư mục READBOOK:

```
.venv\Scripts\python -m app set-admin admin
```

Lệnh sẽ hỏi mật khẩu (không hiện khi gõ).
- Chạy lại với **cùng tên** thì đổi mật khẩu.
- Đặt tên khác khi đã có admin thì bị từ chối: chỉ được có một admin.
- Mật khẩu không bao giờ được ghi ra file. Database chỉ lưu mã băm, và `data/management/library.db` không đưa lên git.

## Dữ liệu (migration 002)

```sql
CREATE TABLE users (id, username UNIQUE, pw_hash, role CHECK (role IN ('admin','viewer')), created_at);
CREATE UNIQUE INDEX users_one_admin ON users(role) WHERE role = 'admin';   -- chỉ một admin
CREATE TABLE sessions (token PRIMARY KEY, user_id, expires_at);
```

- **Mật khẩu:** `hashPass()` dùng `hashlib.scrypt` với salt ngẫu nhiên, lưu dạng `scrypt$n$r$p$salt$hash`. `checkPass()` so sánh bằng `hmac.compare_digest`.
- **Đăng nhập:** `login()` tạo token ngẫu nhiên (`secrets.token_urlsafe`), lưu vào `sessions` với hạn 30 ngày, rồi gửi về trình duyệt dưới dạng cookie `lib_session`. Cookie đặt `HttpOnly` (JavaScript không đọc được) và `SameSite=Lax`.
- **Đăng ký:** `register()` luôn tạo `viewer`. Tên 3–32 ký tự không dấu; mật khẩu ít nhất 8 ký tự.

## Kiểm tra quyền trong API

`routes.py` có hai dependency của FastAPI:

```python
def needUser(request, con) -> Row:      # chưa đăng nhập -> 401
    return auth.userFrom(con, request.cookies.get(COOKIE))

def needAdmin(user = Depends(needUser)):  # không phải admin -> 403
    auth.needAdmin(user)
```

| Endpoint | Quyền |
|----------|-------|
| `POST /api/auth/register`, `/login`, `/logout` | ai cũng gọi được |
| `GET /api/auth/me`, `/api/library`, `/api/books/{id}`, `/covers/{name}` | `needUser` |
| `PATCH /api/books/{id}`, `POST /api/books/{id}/open`, `POST /api/sync` | `needAdmin` |

Với viewer, `forUser()` xoá `note` và `status` khỏi dữ liệu trả về, nên trình duyệt của viewer không bao giờ nhận được hai trường này.

## Mở cho mạng LAN

`config/app.toml` có `host = "0.0.0.0"`, nên máy khác trong mạng vào được qua `http://<IP máy bạn>:8765`. Khi start, terminal in ra địa chỉ này. Lần đầu, Windows Firewall có thể hỏi cho phép Python; chọn **Private network**. Muốn chỉ dùng trên máy mình thì đổi thành `host = "127.0.0.1"`. Mạng đang là *Public* hay firewall chặn: xem [../lib_lan.md](../lib_lan.md).

Middleware `same_site_only` trong `api/app.py` chặn mọi request thay đổi dữ liệu đến từ trang web khác: header `Origin` phải trùng `Host` của app.

## Giao diện

- `components/auth.js` → `showAuth()` vẽ form có 2 tab Đăng nhập / Đăng ký và trả về `{username, role}` khi xong.
- `main.js` → `signIn()` gọi `api.me()`. Nếu nhận 401 thì hiện form.
- Thân trang có class `is-admin` khi là admin. Mọi phần tử `.admin-only` (nút rescan, filter status…) bị ẩn với viewer.
- `detail.js` không vẽ nút mở file, status, note, nút sửa khi `isAdmin()` là false.
- Hết phiên (API trả 401) thì `api.js` phát event `auth-required` và trang tải lại về màn hình đăng nhập.

Test: `tests/app/test_auth.py`.

## Tài khoản lớp (Account, migration 010)

Hướng dẫn dùng: [../../account/account.md](../../account/account.md). Thiết kế: [../../account/step/15_app_account.md](../../account/step/15_app_account.md).

```sql
CREATE TABLE accounts (user_id PK → users ON DELETE CASCADE, is_sv, is_learn, is_lecture, can_pptx, locked);
CREATE TABLE account_chapters (user_id → users ON DELETE CASCADE, year, title, chapter, PRIMARY KEY (all four));
```

- Tài khoản lớp vẫn có `users.role = 'viewer'`. Lý do: SQLite không sửa được `CHECK` của cột `role` nếu không dựng lại bảng, mà dựng lại thì `ON DELETE CASCADE` xoá hết phiên.
- **Một chỗ kiểm tra quyền:** `app/services/access.py`.
  - `accessOf(con, user)` trả về `Access(admin, learn, lecture, pptx, grants, is_class)`.
  - Kiểm tra quyền: `canRead`, `canView`, `canPptx`, `canImage`.
  - `booksOf(acc, lecture)` trả về các cuốn tài khoản xem được.
  - Ảnh của bản đọc theo chương trong tên file: `01.3.jpg` thuộc chương `01` hoặc `_01`.
- **Khoá:**
  - `login()` từ chối ("Tài khoản này đang bị khoá").
  - `sessionUser()` bỏ qua tài khoản đang khoá, nên máy đang mở nhận 401 và về màn hình đăng nhập.
  - Khoá, đổi mật khẩu, xoá đều xoá mọi phiên (`accounts.dropSessions`).
- **`/api/auth/me`** trả thêm `kind` (`admin | class | viewer`), `learn`, `lecture`, `pptx`. Web dùng các trường này cho:
  - thanh chức năng (`js/shell/areas.js`);
  - chế độ chỉ xem (`isClass()` trong `store.js`).

| Endpoint | Quyền |
|----------|-------|
| `/api/account/*` (danh sách, tạo, công tắc, mật khẩu, xoá, cấp chương, catalog) | `needAdmin` |
| `GET /api/translate/books`, `…/{y}/{t}`, `…/chapters/{key}`, `…/img/{name}` | `needUser`. Admin như cũ; tài khoản lớp lọc theo chương được cấp, không có bản `md/` thô |
| `GET /api/slide/books`, `…/{y}/{t}`, `…/slides`, `…/pdf`, `…/pptx` | `needUser`. Tài khoản lớp lọc theo chương được cấp; PPTX cần `can_pptx` |
| Mọi route khác của Translate, Slide, `/api/queue` | `needAdmin` |

Test: `tests/account/`, `tests/translate/test_class_access.py`, `tests/slide/test_class_access.py`, `tests/web/areas.test.mjs`, `tests/web/accountgrants.test.mjs`.
