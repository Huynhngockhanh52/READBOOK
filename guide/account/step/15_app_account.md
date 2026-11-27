# 15. Chức năng Account: tài khoản lớp, cấp chương, chế độ chỉ xem

Ngày: 2026-11-19. Trạng thái: **đã duyệt** 2026-11-19 ("làm đi, chỉ trên laptop thôi"). Plan: [15_app_account_plan.md](15_app_account_plan.md).

## Yêu cầu (lời anh/chị)

Đợt này:
- "bây giờ, viết chức năng account được không?"
- Chọn hướng **B**: làm trang Account, và mở luôn chế độ chỉ xem trong app hiện tại.
- "1 lớp chỉ cần 1 tài khoản vì chỉ xem thôi mà"
- "Tải PPTX … cho một button cho phép nữa"
- "Lưu pdf thì bình thường, không sao cả"
- "Cấp chương thì cho đọc và xem slide luôn"
- Bản đề xuất trang Account và phần sinh viên thấy gì: "oke".
- Sinh viên xem bằng gì: "làm đi, chỉ trên labptop thôi".

Từ thiết kế 12 (ngày 2026-11-14):
- "Viewer chỉ có một vài viewer có cột `is_learn` được cho phép đọc và `is_lecture` được cho phép xem slide thôi, các viewer khác không cho phép."
- "Khi lên lớp, tôi sẽ yêu cầu kết nối chung một mạng Wi-Fi và giao một tài khoản cho các sinh viên xem bài giảng và slide chỉ định."
- "Tôi cần trang quản trị: chọn sách, chọn chương cho phép xem; có cột `is_sv` … nằm trong trang quản trị người dùng, là một chức năng lớn nữa."
- "Tạo một bảng trong db là `accounts` để quản lý."

Từ thiết kế 14 (Slide): "Có thể cho phép tải file xuống nhưng cái này sẽ chỉ định trong accounts."

## Mục đích

Admin (giảng viên) tạo **một tài khoản cho mỗi lớp** và chọn những chương sinh viên lớp đó được xem. Trên lớp, cả lớp vào chung Wi-Fi, đăng nhập bằng tài khoản được giao, rồi đọc bản dịch và xem slide của đúng các chương đó, ngay trong app hiện tại. Sinh viên chỉ xem, không chạy hay sửa được gì.

## Mục tiêu

1. Thẻ **Account** trên menu (đang hiện "Sắp có") thành trang thật, chỉ admin thấy. Trang này dùng để:
   - tạo tài khoản lớp;
   - bật hay tắt các quyền Đọc, Slide, Tải PPTX;
   - cấp chương;
   - đổi mật khẩu;
   - khoá hoặc mở khoá, xoá.
2. Tài khoản lớp vào **Translate** chỉ có thẻ **Đọc**, vào **Slide** chỉ có thẻ **Xem**. Cả hai chỉ hiện những chương được cấp.
3. Server kiểm tra quyền ở **mọi** API. Tự gõ đường dẫn cũng không đọc được chương chưa cấp; ẩn nút trên giao diện chỉ là phần phụ.
4. Cấp một chương là cho cả đọc bản dịch lẫn xem slide của chương đó.
5. Có thêm tài liệu hướng dẫn `guide/account/account.md`.

## Không làm / để sau

- **Module web riêng cho sinh viên** (hướng C). Hướng B không chặn việc làm module này về sau.
- **Tài khoản riêng cho từng sinh viên**, và việc duyệt viewer tự đăng ký thành sinh viên. Mỗi lớp dùng một tài khoản do admin tạo.
- **Cấp riêng quyền đọc và quyền xem slide** cho từng chương. Một chương chỉ có một ô tick.
- **"Cả sách"**, tức tự cấp luôn những chương thêm vào `book.toml` sau này. "Chọn hết" chỉ tick những chương đang có.
- **Chặn lưu PDF.** Trình xem PDF của trình duyệt luôn có nút lưu, và anh/chị đồng ý như vậy là được.
- Hạn dùng hay lịch mở tài khoản, sinh viên tự đổi mật khẩu, giới hạn số lần đăng nhập sai, HTTPS.
- Pipeline vẫn hiện "Sắp có".
- **Điện thoại.** Sinh viên xem trên laptop. Trên điện thoại, trình duyệt thường không hiện PDF nhúng trong trang (Chrome Android) và bỏ qua `#page=N`. Không làm gì riêng cho điện thoại: không pdf.js, không xuất ảnh. Nút "Mở PDF tab mới" vẫn có như hiện nay.

## Không được xảy ra

- Tài khoản lớp đọc được bản dịch, slide, PDF, PPTX hay ảnh của chương chưa được cấp, bằng bất kỳ URL nào.
- Tài khoản lớp tải được PPTX khi chưa bật Tải PPTX.
- Tài khoản lớp làm được những việc chỉ dành cho admin:
  - chạy hay dừng lượt, xem hàng đợi;
  - duyệt, bỏ duyệt, sửa chia chương, tạo cuốn dịch;
  - mở file hay thư mục trên máy chủ;
  - xem file sách gốc (`/source`);
  - thấy `options`, model, đường dẫn file.
- Tài khoản đã khoá vẫn dùng tiếp được nhờ phiên đăng nhập cũ.
- Người không phải admin tạo được tài khoản lớp hay cấp được chương. Có thêm một admin thứ hai.
- Mất tài khoản, phiên đăng nhập hay dữ liệu Management hiện có khi chạy migration.
- Mật khẩu (kể cả của tài khoản lớp) bị ghi ra file, log, tài liệu hay response. Database chỉ lưu mã băm.
- Account ghi hay xoá file trong `data/<năm>/<sách>/`. Quyền chỉ nằm trong database.
- Translate và Slide của admin thay đổi cách dùng.

## Hiện trạng (đã đọc code ngày 2026-11-19)

- **Bảng `users`** (`migrate_002.sql`): `role CHECK (role IN ('admin','viewer'))`, chỉ một admin (`users_one_admin`). `sessions(token, user_id → users ON DELETE CASCADE, expires_at)`, phiên kéo dài 30 ngày, cookie `lib_session`. Database thật đang có 1 admin và 1 viewer.
- **`app/services/auth.py`:**
  - `register()` luôn tạo viewer.
  - `login()` không biết khái niệm khoá tài khoản.
  - `userFrom()` → `users_repo.sessionUser()`.
  - `publicUser()` trả `{username, role}`; `UserOut.role` là `Literal["admin","viewer"]`.
  - Một tài khoản đăng nhập trên nhiều máy cùng lúc thì đã được, vì mỗi lần đăng nhập tạo một phiên mới.
- **Translate (`translate/api.py`):**
  - Mọi route dùng `needAdmin`, trừ `GET …/chapters/{key}` và `GET …/img/{name}`. Hai route này dùng `needUser` rồi gọi `service.canRead(user, year, title, key)`, hiện chỉ trả `True` cho admin.
  - `readChapter()` đọc theo thứ tự `done/` → `docx/` → `md/` (bản thô), và trả kèm `original` (bản tiếng Anh, cho chế độ song ngữ).
  - Ảnh nằm chung ở `trans/read/img/`, không chia theo chương.
- **Slide (`slide/api.py`):** mọi route dùng `needAdmin`, gồm `books`, `detail`, `slides`, `pdf`, `pptx`, `open`.
- **Web:**
  - `main.js` có `AREAS = [management, translate, slide, pipeline, account]`. `renderArea()` luôn đưa người không phải admin về `management`, và viewer không thấy thanh chức năng.
  - Trang danh sách và trang một cuốn của cả Translate lẫn Slide đều vẽ khung hàng đợi (`renderQueue`).
  - Translate có `newBook.js` (tạo cuốn dịch) và `process.js` (Xử lý, nút "Mở DOCX", "Mở thư mục").
  - Slide có `process.js`, và nút "Xuất PDF" trong `viewer.js`.

## Cách làm đã chọn

### Các hướng đã cân nhắc

| Hướng | Là gì | Đổi lại |
|---|---|---|
| A | Chỉ làm trang Account và kiểm tra quyền ở API | Cấp quyền xong sinh viên vẫn chưa có chỗ nào để xem, đến khi có module riêng |
| **B (đã chọn)** | Làm Account, và cho tài khoản lớp dùng thẻ Đọc của Translate, thẻ Xem của Slide ở chế độ chỉ xem | Dùng lại trình đọc và trình xem slide đã có, nên dùng được trên lớp sớm nhất. App chung cần có thêm chế độ chỉ xem |
| C | Làm Account kèm một module web riêng cho sinh viên ngay đợt này | Việc lớn nhất, phải làm lại trình đọc và trình xem |

### Ba loại tài khoản

| Loại | Tạo bằng cách nào | Được làm gì |
|---|---|---|
| Admin | Dòng lệnh (`python -m app set-admin`), chỉ có một | Mọi thứ, như hiện nay, cộng thêm trang Account |
| **Lớp** | Admin tạo trong trang Account | Như viewer, cộng thêm Translate → Đọc và Slide → Xem cho những chương được cấp, tuỳ ba công tắc |
| Viewer | Tự đăng ký, như hiện nay | Chỉ xem danh mục ở Management. Không đổi gì |

*Quyết định của Claude:* tài khoản lớp vẫn có `users.role = 'viewer'`, và có thêm một dòng trong bảng mới `accounts` với `is_sv = 1`. Lý do: SQLite không sửa được `CHECK` của `users.role`. Muốn sửa phải dựng lại bảng `users`, mà dựng lại thì `ON DELETE CASCADE` sẽ xoá hết phiên đăng nhập (migrate_009 cũng tránh việc này vì lý do tương tự). Trong code, "là tài khoản lớp" nghĩa là có dòng `accounts` với `is_sv = 1`.

### Dữ liệu (migration 010)

```sql
CREATE TABLE accounts (
    user_id    INTEGER PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    is_sv      INTEGER NOT NULL DEFAULT 1,   -- tài khoản lớp (admin tạo)
    is_learn   INTEGER NOT NULL DEFAULT 1,   -- Đọc bản dịch
    is_lecture INTEGER NOT NULL DEFAULT 1,   -- Xem slide
    can_pptx   INTEGER NOT NULL DEFAULT 0,   -- Tải PPTX
    locked     INTEGER NOT NULL DEFAULT 0    -- khoá: không đăng nhập được, phiên cũ hết hiệu lực
);
CREATE TABLE account_chapters (                -- chương được cấp: cho cả đọc và xem slide
    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    year    TEXT NOT NULL,                     -- tên thư mục năm trong data/
    title   TEXT NOT NULL,                     -- tên thư mục sách
    chapter TEXT NOT NULL,                     -- khoá chương trong book.toml ("01", "_00"…)
    PRIMARY KEY (user_id, year, title, chapter)
);
```

- Một cuốn được nhận ra bằng `data/<năm>/<tên sách>`, giống mọi API của Translate và Slide. Đổi tên thư mục thì phải cấp lại.
- Quyền đã cấp cho một thư mục hay chương không còn tồn tại thì bị bỏ qua khi kiểm tra. Lần lưu tiếp theo ở bảng cấp chương sẽ xoá hẳn chúng (*quyết định của Claude*).

### Một chỗ kiểm tra quyền: `app/services/access.py`

Mọi route của Translate và Slide hỏi quyền qua module này, không route nào tự kiểm tra riêng. `service.canRead()` của Translate chuyển về đây.

- `accessOf(con, user)` trả về quyền của một tài khoản:
  - admin: được hết;
  - tài khoản lớp chưa khoá: `learn`, `lecture`, `pptx`, và các chương được cấp theo từng cuốn;
  - tài khoản còn lại: không được gì.
- `canRead(acc, year, title, key)`: là admin, hoặc `is_learn` và chương đã được cấp.
- `canView(acc, year, title, key)`: là admin, hoặc `is_lecture` và chương đã được cấp.
- `canPptx(acc, year, title, key)`: là admin, hoặc `canView` và `can_pptx`.
- **Ảnh:** kiểm tra theo chương, dựa vào tên file. Ảnh của bản đọc tên là `<chương>.<n>.jpg`, do `slide/docx2md.py:docxMd` đặt, với `<chương>` là khoá chương đã bỏ dấu `_` ở đầu, ví dụ `01.3.jpg`. Được xem khi `canRead` đúng với khoá `<chương>` hoặc `_<chương>`. Tên ảnh không theo mẫu này: chỉ admin xem được. Không cần đổi pipeline. (Ghi chú của review: nếu một cuốn có cả chương `01` lẫn `_01` thì ảnh của hai chương trùng tiền tố. Khi đó cấp một trong hai chương là xem được ảnh của cả hai. Chấp nhận được.)

### Đăng nhập, khoá, đổi mật khẩu

- `login()` từ chối tài khoản đang khoá, báo "Tài khoản này đang bị khoá".
- `sessionUser()` không trả về tài khoản đang khoá. Vì vậy các máy đang mở app bị đăng xuất ở request kế tiếp: API trả 401, trang tải lại về màn hình đăng nhập (đã có sẵn qua event `auth-required`).
- **Khoá**, **đổi mật khẩu** và **xoá** đều xoá mọi phiên của tài khoản đó (*quyết định của Claude*). Ví dụ đổi mật khẩu cho lớp khoá mới thì máy của lớp cũ bị đăng xuất.
- Mật khẩu tài khoản lớp theo luật hiện có: tối thiểu 8 ký tự, tên 3–32 ký tự không dấu (`checkNew`). Lưu bằng `hashPass()`.
- `/api/auth/me` trả thêm quyền để web biết vẽ gì: `kind` ∈ `admin | class | viewer`, cùng `learn`, `lecture`, `pptx`. Header hiện nhãn **"Lớp"** cho tài khoản lớp (viewer vẫn là "Chỉ xem").

### API mới: `/api/account` (chỉ admin)

| Route | Việc |
|---|---|
| `GET /api/account/accounts` | Mọi tài khoản: tên, loại, ba công tắc, đang khoá hay không, số sách và số chương được cấp, ngày tạo |
| `POST /api/account/accounts` | Tạo tài khoản lớp `{username, password}`. Mặc định Đọc bật, Slide bật, Tải PPTX tắt |
| `PATCH /api/account/accounts/{id}` | Đổi `is_learn`, `is_lecture`, `can_pptx`, `locked`. Chỉ áp dụng cho tài khoản lớp |
| `PUT /api/account/accounts/{id}/password` | Đặt mật khẩu mới cho tài khoản lớp |
| `DELETE /api/account/accounts/{id}` | Xoá tài khoản lớp hoặc viewer tự đăng ký. Không bao giờ xoá admin |
| `GET /api/account/accounts/{id}/chapters` | Các chương đang được cấp `[{year, title, key}]` |
| `PUT /api/account/accounts/{id}/chapters` | Thay toàn bộ danh sách chương được cấp. Chương không có trong `book.toml` bị từ chối |
| `GET /api/account/catalog` | Mọi cuốn trong `data/` cùng các chương. Mỗi chương có tiêu đề, đã có bản đọc chưa (`done/` hay `docx/`), đã có slide chưa (PDF). Dùng cho bảng cấp chương |

*Quyết định của Claude:* cho xoá cả viewer tự đăng ký, để dọn những tài khoản không dùng. Viewer không có công tắc hay chương được cấp.

### Translate và Slide với tài khoản lớp

Những route **đổi từ `needAdmin` sang `needUser`, có lọc theo quyền:**

| Route | Admin | Tài khoản lớp |
|---|---|---|
| `GET /api/translate/books` | Như hiện nay | Chỉ những cuốn có chương được cấp, và chỉ khi `is_learn`. Nếu `is_learn` tắt: 403 |
| `GET /api/translate/books/{y}/{t}` | Như hiện nay | Chỉ các chương được cấp. Không có `source`, `options`. Vẫn có `stem`, vì web cần nó để tìm ảnh bìa, và viewer vốn đã nhận `stem` qua `/api/library`. Cuốn không được cấp chương nào: 403 |
| `GET …/chapters/{key}` | `done/` → `docx/` → `md/` | `canRead`. Chỉ `done/` → `docx/`, không bao giờ bản `md/` thô. Không có thì báo "Chương này chưa có bản để đọc" |
| `GET …/img/{name}` | Như hiện nay | Theo quy tắc ảnh ở trên |
| `GET /api/slide/books`, `GET /api/slide/books/{y}/{t}` | Như hiện nay | Như hai dòng Translate, nhưng xét `is_lecture` |
| `GET …/chapters/{key}/slides`, `…/pdf` | Như hiện nay | `canView` |
| `GET …/chapters/{key}/pptx` | Như hiện nay | `canPptx` |

- Mọi route khác của Translate và Slide **vẫn chỉ admin**: tạo cuốn, gợi ý và lưu chia chương, `source`, `outline`, duyệt và bỏ duyệt, `open`. `/api/queue` cũng chỉ admin.
- Response gửi cho tài khoản lớp chỉ có những trường mà trình đọc và trình xem cần. Không có đường dẫn file, model, `options`, template.
- *Quyết định của Claude:* sinh viên thấy **lời giảng** (speaker notes) trong danh sách slide như admin, vì lời giảng được soạn từ nội dung sách và giúp sinh viên ôn bài.

### Web

**Thanh chức năng**

| Tài khoản | Thấy những thẻ nào |
|---|---|
| Admin | Đủ năm thẻ |
| Lớp | Management, cộng Translate khi `learn`, cộng Slide khi `lecture` |
| Viewer | Như hiện nay: chỉ Management, không có thanh chức năng |

*Quyết định của Claude:* lần đầu đăng nhập, tài khoản lớp vào Translate nếu được đọc, không thì vào Slide. Từ lần sau thì vào thẻ dùng lần trước, nếu thẻ đó vẫn được phép.

**Trang Account** (`js/account/`, `css/account.css`), giữ đúng bố cục đã duyệt:

```
Account                                                    [+ Tạo tài khoản lớp]
 Tài khoản     Loại    Đọc  Slide  Tải PPTX  Được xem
 lop-ai-k45    Lớp     [x]  [x]    [ ]       2 sách, 7 chương   Cấp chương · Đổi mật khẩu · Khoá · Xoá
 lop-ml-k46    Lớp     [x]  [x]    [x]       1 sách, 3 chương   ...
 nguyenvan     Viewer  tự đăng ký, chỉ xem danh mục           Xoá
 admin         Admin
```

- Bấm vào ô công tắc là lưu ngay.
- Tài khoản đang khoá thì cả dòng mờ đi, có nhãn "Đang khoá", và nút đổi thành "Mở khoá".
- Xoá: hỏi xác nhận, nêu tên tài khoản.

**Bảng cấp chương:**

```
Cấp chương cho lop-ai-k45
 Hands-On RAG for Production (2026)           [Chọn hết] [Bỏ hết]
   [x] 01 Introduction to RAG        dịch ✓   slide ✓
   [x] 02 Data ingestion             dịch ✓   slide –
   [ ] 03 Retrieval                  chưa dịch
 RAG with Python Cookbook (2026)   ▸
                                                     [Lưu]
```

- Mỗi cuốn là một nhóm thu gọn được. Cuốn đang có chương được cấp thì mở sẵn.
- Tick được cả chương chưa dịch hay chưa có slide, để cấp trước cho bài sau. Bản dịch hay slide có lúc nào thì sinh viên thấy lúc đó.
- Đóng bảng khi chưa lưu thì hỏi lại trước khi bỏ thay đổi.

**Chế độ chỉ xem trong Translate và Slide** (khi `kind = class`):
- **Danh sách sách:** chỉ những cuốn được cấp. Không có khung hàng đợi, không có nút tạo cuốn dịch.
- **Một cuốn:** không có thanh thẻ Đọc/Xử lý, mở thẳng vào Đọc (Translate) hoặc Xem (Slide). Không có khung hàng đợi.
- **Trình đọc:** vẫn có đủ chế độ Tiếng Việt và Song ngữ.
- **Danh sách chương:** chỉ những chương được cấp. Chương được cấp mà chưa có nội dung thì hiện mờ, với dòng "Chưa có" (*quyết định của Claude*).
- **Trình xem slide:** không có nút "Xuất PDF" hay "Mở thư mục". Nút "Tải PDF" và "Mở PDF tab mới" thì vẫn có. Nút "Tải PPTX" chỉ hiện khi được bật.
- Nút "Tải lại" và việc tự đọc lại khi quay về cửa sổ vẫn hoạt động như hiện nay.

### Mã nguồn (*đề xuất của Claude*)

- `src/code/app/db/migrate_010.sql`, thêm vào `MIGRATIONS`.
- `src/code/app/repositories/accounts.py`: các câu truy vấn của `accounts` và `account_chapters`.
- `src/code/app/services/access.py`: chỗ kiểm tra quyền duy nhất (phần trên).
- `src/code/account/` gồm `api.py`, `service.py`, `schemas.py`: trang Account, đặt cạnh `management/`, `translate/`, `slide/`.
- `app/services/auth.py`: thêm luật khoá, và `publicUser` trả thêm quyền. Sửa `app/api/schemas.py:UserOut` tương ứng.
- `translate/api.py`, `translate/service.py`, `slide/api.py`, `slide/service.py`: lọc theo quyền như bảng trên.
- Web: `js/account/*`, `css/account.css`. Sửa thêm:
  - `main.js`: thẻ theo loại tài khoản;
  - `translate/*` và `slide/*`: chế độ chỉ xem;
  - `index.html`: bỏ "Sắp có" của Account.
- Tên hàm và biến theo `READBOOK/.claude/CLAUDE.md`: camelCase / snake_case, tối đa 15 ký tự.

## Kiểm thử

- **`tests/account/`:**
  - `access.py`: admin, tài khoản lớp có và không có chương, tắt `is_learn` / `is_lecture` / `can_pptx`, tài khoản đang khoá, viewer, quyền cấp cho thư mục không còn tồn tại.
  - API Account: admin làm được mọi việc. Viewer và tài khoản lớp nhận 403. Không tạo được tên trùng hay mật khẩu ngắn. Không xoá hay khoá được admin. PATCH không áp dụng cho viewer.
  - Khoá, đổi mật khẩu, xoá đều làm phiên cũ hết hiệu lực. Đăng nhập khi đang khoá bị từ chối.
  - Migration 010 chạy trên database có sẵn users và sessions mà không mất dòng nào.
- **`tests/translate/`, `tests/slide/`:** với tài khoản lớp:
  - chương được cấp thì đọc được, chương không được cấp nhận 403, ở mọi route trong bảng trên;
  - chương chỉ có `md/` thô thì không đọc được;
  - ảnh `01.1.jpg` xem được khi có chương `01`; ảnh `02.1.jpg` của chương chưa cấp nhận 403;
  - `detail` không có `source` và `options`;
  - PPTX chỉ tải được khi `can_pptx`;
  - mọi route chỉ admin vẫn trả 403;
  - `/api/queue` trả 403.
- **`tests/web/`:** hàm chọn danh sách thẻ theo loại tài khoản, nếu tách ra được thành hàm thuần.
- **Kiểm tra trên trình duyệt** (Edge headless, dữ liệu tạm, không dùng `data/` thật):
  - admin tạo tài khoản lớp và cấp hai chương;
  - đăng nhập tài khoản lớp, thấy đúng hai chương ở Đọc và Xem, không thấy Xử lý hay hàng đợi;
  - admin khoá tài khoản thì tài khoản lớp bị đăng xuất.
  - Xoá profile Edge sau khi chạy.
- Toàn bộ `pytest` và `node --test tests/web/*.test.mjs` phải xanh.

## Tài liệu

- **Mới:** `guide/account/account.md`. Hướng dẫn cho admin:
  - tạo tài khoản lớp và cấp chương;
  - khoá hoặc đổi mật khẩu sau mỗi khoá học;
  - sinh viên thấy gì;
  - cách cho lớp vào qua Wi-Fi (trỏ sang `guide/management/lib_lan.md`).
- **Sửa:**
  - `guide/management/lib_flow/10-tai-khoan-phan-quyen.md`: thêm loại tài khoản lớp, bảng `accounts`, quyền của các route mới.
  - `guide/trans/translate.md`, `guide/slide/slide.md`: bỏ câu "chỉ admin dùng được", thay bằng phần tài khoản lớp thấy gì.
  - Dòng "Viewer chỉ xem…" trong `READBOOK/.claude/CLAUDE.md`: thêm tài khoản lớp và `access.py`.

## Để builder quyết

- Câu chữ trên giao diện, toast, bố cục chi tiết và CSS của trang Account, miễn là giữ bố cục đã duyệt ở trên.
- Bảng cấp chương là dialog hay panel mở ngay trong trang.
- Tên trường JSON cụ thể, cách sắp xếp danh sách tài khoản.
- Chế độ chỉ xem làm bằng tham số truyền vào module hay đọc từ `state.user`.

## Đã làm, và chỗ khác thiết kế

Làm ngày 2026-11-19 theo [15_app_account_plan.md](15_app_account_plan.md). Test: 336 test Python xanh (1 bỏ qua), 43 test JS xanh. Kiểm tra trên Edge headless bằng dữ liệu tạm (23 bước):
- tạo tài khoản lớp và cấp chương;
- tài khoản lớp chỉ thấy Đọc / Xem;
- Tải PPTX theo công tắc;
- khoá thì về màn hình đăng nhập.

Những chỗ làm thêm hoặc khác bản thiết kế:
- `Access` có thêm trường `is_class`, để `/api/auth/me` vẫn báo "class" khi cả Đọc lẫn Slide đều tắt.
- Tài khoản lớp hỏi một chương chưa có bản đọc (chỉ có `md/` thô, hoặc chưa có gì): trả 404 "Chương này chưa có bản để đọc".
- Các route của từng tài khoản (`PATCH`, mật khẩu, chương) trả 422 khi gặp admin hay viewer tự đăng ký, và 404 khi id không tồn tại.
- Hộp tạo tài khoản và đổi mật khẩu che mật khẩu sẵn, có ô "Hiện mật khẩu", vì màn hình có thể đang chiếu cho cả lớp. Mật khẩu không bị cắt khoảng trắng.
- Với tài khoản lớp, trình đọc không hiện nhãn nguồn ("DOCX chưa duyệt" chỉ admin cần biết).
- Sau review, sửa hai lỗi:
  - Đổi tên thư mục một cuốn đã cấp xong thì bảng cấp chương không lưu được nữa. Nay chỉ trả về những quyền còn tồn tại.
  - Cả lớp mở cùng lúc một chương vừa đổi DOCX thì có máy nhận lỗi. Nay việc chuyển DOCX sang bản đọc khoá theo từng chương: máy đến sau chờ rồi đọc bản vừa chuyển.
