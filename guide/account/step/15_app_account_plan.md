# Account (tài khoản lớp) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Admin tạo tài khoản lớp, cấp chương; tài khoản lớp đọc bản dịch (Translate → Đọc) và xem slide (Slide → Xem) của đúng các chương đó, chỉ xem.

**Architecture:** Bảng mới `accounts` + `account_chapters` (migration 010). Một module kiểm tra quyền `app/services/access.py` mà mọi route Translate/Slide hỏi qua. Gói mới `src/code/account/` cho API trang Account. Web: trang Account mới, và chế độ chỉ xem trong module Translate/Slide hiện có (cờ `kind === "class"` từ `/api/auth/me`).

**Tech Stack:** Python 3.12, FastAPI, SQLite (migrations theo `PRAGMA user_version`), pytest + TestClient; vanilla JS ES modules, `node --test`.

**Spec:** `guide/account/step/15_app_account.md`

## Global Constraints

- Không commit (quy tắc của anh/chị). Mỗi task ghi vào ledger bằng lần chạy test, không bằng commit.
- Tên hàm camelCase, tên biến snake_case, tối đa 15 ký tự; biến vòng lặp tối đa 5 ký tự (`READBOOK/.claude/CLAUDE.md`). Chỉ áp dụng cho code mới.
- Đổi schema thì thêm `migrate_010.sql` vào `app/db/connection.py:MIGRATIONS`. Không sửa migration cũ.
- Chỉ một admin. `users.role` vẫn chỉ có `admin | viewer`. Tài khoản lớp là `role='viewer'` cộng dòng `accounts.is_sv = 1`.
- Mật khẩu chỉ lưu dạng `auth.hashPass()`. Không bao giờ có trong response, log, file hay tài liệu. Luật tên và mật khẩu theo `auth.checkNew` (3–32 ký tự `[A-Za-z0-9_.-]`, mật khẩu ≥ 8).
- Mặc định của tài khoản lớp mới: `is_learn=1, is_lecture=1, can_pptx=0, locked=0`.
- Tài khoản lớp đọc theo thứ tự `done/` → `docx/`, không bao giờ `md/` thô. Thông báo khi thiếu: "Chương này chưa có bản để đọc".
- Thông báo khi đăng nhập tài khoản đang khoá: "Tài khoản này đang bị khoá".
- Nhãn header của tài khoản lớp: "Lớp". Viewer vẫn là "Chỉ xem".
- Response cho tài khoản lớp không có `source`, `options`, `model`, `template`, đường dẫn file. Vẫn có `stem`.
- Account không ghi file trong `data/`. Kiểm tra trên trình duyệt chỉ dùng dữ liệu tạm, xoá profile Edge sau khi chạy.
- Chỉ nhắm laptop. Không làm gì riêng cho điện thoại.
- Lệnh test (chạy ở `READBOOK/`):
  - `.venv/Scripts/python -m pytest -o addopts="" -q -p no:cacheprovider <paths>`
  - `node --test tests/web/*.test.mjs`

## Review Focus

1. **Tài khoản bị khoá, đổi mật khẩu hay bị xoá giữa buổi học.** Phiên cũ phải hết hiệu lực ngay ở request kế tiếp: API trả 401 và web về màn hình đăng nhập. Test nằm ở Task 2 và Task 3.
2. **Quyền cấp cho cuốn hay chương không còn** (đổi tên thư mục, sửa `book.toml`). Kiểm tra quyền bỏ qua chúng, danh sách không lỗi 500, và lưu bảng cấp chương lần sau thì quyền cũ biến mất. Test ở Task 1 và Task 3.
3. **Khoá chương có dấu `_` ở đầu** (`_00`) và ảnh `00.1.jpg`. Ảnh phải xem được khi được cấp `_00`. Test ở Task 1 và Task 4.
4. **Admin tự thao tác lên chính mình** (PATCH, DELETE, đổi mật khẩu theo id của admin). Phải bị từ chối, và không bao giờ mất admin. Test ở Task 3.
5. **Tài khoản lớp tắt `is_learn` nhưng bật `is_lecture`.** Translate trả 403, Slide vẫn chạy. Trên web, thẻ Translate biến mất và trang mở vào Slide. Test ở Task 4, Task 5 và Task 6.

---

### Task 1: Database và kiểm tra quyền

**Files:**
- Create: `src/code/app/db/migrate_010.sql`, `src/code/app/repositories/accounts.py`, `src/code/app/services/access.py`
- Modify: `src/code/app/db/connection.py` (MIGRATIONS += migrate_010)
- Test: `tests/account/__init__.py`, `tests/account/test_access.py`

**Interfaces:**
- Produces, `app/repositories/accounts.py`:
  - `accountOf(con, user_id) -> Row | None`
  - `addAccount(con, user_id) -> None` (dùng các giá trị mặc định)
  - `setFlags(con, user_id, flags: dict) -> None` (khoá của `flags` ⊂ `is_learn, is_lecture, can_pptx, locked`)
  - `grantsOf(con, user_id) -> list[tuple[str, str, str]]` (`year, title, chapter`, sắp theo cả ba)
  - `setGrants(con, user_id, rows) -> None` (thay toàn bộ)
  - `listAccounts(con) -> list[Row]`: mọi user, LEFT JOIN `accounts`, kèm số sách và số chương được cấp
  - `dropSessions(con, user_id) -> None`
- Produces, `app/services/access.py`:
  - `@dataclass(frozen=True) Access(admin: bool, learn: bool, lecture: bool, pptx: bool, grants: dict[tuple[str, str], frozenset[str]])`
  - `accessOf(con, user) -> Access`
  - `canRead(acc, year, title, key) -> bool`
  - `canView(acc, year, title, key) -> bool`
  - `canPptx(acc, year, title, key) -> bool`
  - `canImage(acc, year, title, name) -> bool`
  - `booksOf(acc, lecture: bool) -> dict[tuple[str, str], frozenset[str]]`: các cuốn tài khoản xem được, theo Đọc (`lecture=False`) hoặc Slide (`True`). Admin không dùng hàm này.

- [ ] **Step 1: Viết test hỏng** trong `tests/account/test_access.py`, dùng fixture `con` và `settings` trong `tests/conftest.py`. Có hàm phụ `classUser(con, name="lop-a", **flags)`: tạo user viewer bằng `auth.register`, rồi `accounts.addAccount` + `setFlags`.
  - `test_migration_keeps_users_and_sessions`: tạo database ở version 9 (`MIGRATIONS[:9]`), thêm 1 user và 1 session, chạy `migrate()`. Kết quả: `user_version == 10`, user và session còn nguyên, có bảng `accounts` và `account_chapters`.
  - `test_admin_can_everything`: `canRead/canView/canPptx(accessOf(con, admin), "2024", "X", "01")` đều True.
  - `test_viewer_without_account_gets_nothing`: viewer tự đăng ký có `Access(False, False, False, False, {})`.
  - `test_class_grant_reads_and_views`: cấp `("2024", "X", "01")` thì canRead và canView đúng cho `01`, sai cho `02` và cho cuốn `Y`. canPptx sai (mặc định `can_pptx=0`).
  - `test_flags_turn_views_off`: `is_learn=0` thì canRead sai, canView vẫn đúng. `is_lecture=0` thì ngược lại. `can_pptx=1` và `is_lecture=1` thì canPptx đúng.
  - `test_locked_gets_nothing`: `locked=1` thì mọi `can*` đều sai.
  - `test_image_follows_chapter`: được cấp `01` thì `canImage("01.3.jpg")` đúng, `canImage("02.1.jpg")` sai. Được cấp `_00` thì `canImage("00.1.jpg")` đúng. `canImage("cover.png")` sai với tài khoản lớp, đúng với admin.
  - `test_books_of_by_view`: `booksOf(acc, lecture=False)` rỗng khi `is_learn=0`, có `("2024", "X"): {"01"}` khi bật.
- [ ] **Step 2: Chạy** `pytest tests/account/test_access.py`. Expected: FAIL, lỗi import `app.services.access` / `app.repositories.accounts`.
- [ ] **Step 3: Viết code.**
  - `migrate_010.sql`: hai bảng đúng như spec, mục "Dữ liệu (migration 010)".
  - Repository: thêm, sửa, xoá thì để người gọi bọc trong `transaction`.
  - `canImage`: lấy `chap = name.rsplit(".", 2)[0]` khi tên khớp `^(.+)\.\d+\.(jpg|jpeg|png|gif)$`. Đúng khi `canRead` đúng với `chap` hoặc `"_" + chap`. Tên không khớp mẫu: chỉ admin.
- [ ] **Step 4: Chạy** `pytest tests/account tests/app`. Expected: PASS.
- [ ] **Step 5:** Không commit. Ghi ledger.

### Task 2: Đăng nhập biết khoá, `/api/auth/me` trả quyền

**Files:**
- Modify: `src/code/app/services/auth.py`, `src/code/app/repositories/users.py` (`sessionUser`), `src/code/app/api/auth.py`, `src/code/app/api/schemas.py` (`UserOut`)
- Test: `tests/account/test_auth_lock.py`

**Interfaces:**
- Consumes: `accounts.addAccount/setFlags`, `access.accessOf` (Task 1).
- Produces:
  - `auth.publicUser(user, acc: Access | None = None) -> dict` = `{username, role, kind, learn, lecture, pptx}`, với `kind` ∈ `"admin" | "class" | "viewer"`. Route `/api/auth/me`, `/login`, `/register` truyền `accessOf(con, user)` vào.
  - `UserOut` thêm các trường trên. `kind` là `Literal["admin", "class", "viewer"]`.

- [ ] **Step 1: Viết test hỏng.**
  - `test_locked_cannot_login`: khoá tài khoản thì POST `/api/auth/login` trả 401 với `detail == "Tài khoản này đang bị khoá"`.
  - `test_locked_session_stops_working`: đăng nhập, đặt `locked=1` trực tiếp trong database (không qua `dropSessions`), rồi GET `/api/auth/me`. Expected: 401.
  - `test_me_reports_kind`: admin trả `kind == "admin"`. Viewer trả `"viewer"` và cả ba quyền False. Tài khoản lớp trả `"class"`, `learn` và `lecture` True, `pptx` False.
- [ ] **Step 2: Chạy.** Expected: FAIL (login thành công, `/me` không có `kind`).
- [ ] **Step 3: Viết code.**
  - `login()`: kiểm tra `accounts.locked` sau khi mật khẩu đúng, đúng thì raise `Unauthorized("Tài khoản này đang bị khoá")`.
  - `sessionUser`: thêm `LEFT JOIN accounts a ON a.user_id = u.id ... AND COALESCE(a.locked, 0) = 0`.
- [ ] **Step 4: Chạy** `pytest tests/account tests/app tests/management/test_api.py`. Expected: PASS. Test auth cũ vẫn xanh.
- [ ] **Step 5:** Không commit. Ghi ledger.

### Task 3: API trang Account (`/api/account`)

**Files:**
- Create: `src/code/account/__init__.py`, `src/code/account/api.py`, `src/code/account/service.py`, `src/code/account/schemas.py`
- Modify: `src/code/app/api/app.py` (`include_router(account_api.router)`)
- Test: `tests/account/test_api.py`

**Interfaces:**
- Consumes: Task 1 (repository), `auth.checkNew/hashPass`, `translate.workspace.listBooks/readBook/bookIdOf`, `translate.status.bookFrom/chapterStatus`, `slide.service.chapterRows` (hoặc `book.pdfPath`).
- Produces: các route `/api/account/*` theo bảng "API mới" trong spec. Tất cả dùng `needAdmin`. Hình dạng JSON:
  - Danh sách: `[{id, username, kind, learn, lecture, pptx, locked, books, chapters, created_at}]`
  - Tạo, PATCH: trả lại dòng của tài khoản đó.
  - Chương: `{chapters: [{year, title, key}]}`
  - Catalog: `[{year, title, chapters: [{key, title, read: bool, slide: bool}]}]`. `read` nghĩa là có `done/` hoặc `docx/`, `slide` nghĩa là có PDF. Cuốn có `book.toml` lỗi thì bỏ qua.
- Schemas:
  - `NewClassIn{username, password}`
  - `FlagsIn{is_learn?, is_lecture?, can_pptx?, locked?}` (`extra="forbid"`)
  - `PasswordIn{password}`
  - `GrantsIn{chapters: list[{year, title, key}]}`

- [ ] **Step 1: Viết test hỏng.** Fixture `client`: admin đăng nhập, giống `tests/slide/test_api.py`. Hàm phụ `makeBook` dùng `writeBook`, tạo cuốn `2024/X` có chương `01`, `02`.
  - `test_create_class_account`: POST trả 200 với `kind == "class"`, `learn`/`lecture` True, `pptx` False. Tên trùng: 422. Mật khẩu 7 ký tự: 422. Response không có khoá nào chứa "pass".
  - `test_non_admin_forbidden`: với viewer và với tài khoản lớp, mọi route `/api/account/*` trả 403.
  - `test_patch_flags_and_lock_drops_sessions`: tài khoản lớp đăng nhập ở client thứ hai. Admin PATCH `{locked: true}` thì client thứ hai GET `/api/auth/me` nhận 401. PATCH `{locked: false}` thì đăng nhập lại được, các chương được cấp còn nguyên.
  - `test_password_change_drops_sessions`: PUT mật khẩu mới. Phiên cũ nhận 401, mật khẩu cũ bị 401, mật khẩu mới 200.
  - `test_admin_is_untouchable`: PATCH, PUT password, DELETE theo id của admin đều trả 422 hoặc 403. Admin vẫn đăng nhập được. PATCH lên viewer tự đăng ký trả 422.
  - `test_delete_class_and_viewer`: DELETE tài khoản lớp thì `accounts` và `account_chapters` của nó biến mất (cascade). DELETE viewer: 200.
  - `test_grants_replace_and_validate`: PUT `[01]` rồi GET trả `[01]`. PUT `[02]` thì chỉ còn `02`. Chương `99` hoặc cuốn không tồn tại: 422 và không ghi gì.
  - `test_catalog_marks_read_and_slide`: tạo `trans/docx/X_01.docx` (file rỗng là đủ, chỉ kiểm tra có file) và `slide/pdf/X_01.pdf`. Catalog có `01` với `read` và `slide` True, `02` với cả hai False.
  - `test_list_counts_and_stale_grants`: chèn thẳng một quyền `("2024", "Gone", "01")` vào database. Danh sách vẫn 200, `books`/`chapters` chỉ đếm cuốn và chương còn tồn tại. PUT chương lần sau thì quyền cũ biến mất.
- [ ] **Step 2: Chạy.** Expected: FAIL (404).
- [ ] **Step 3: Viết code.**
  - Tạo tài khoản: `auth.checkNew` → `users_repo.addUser(..., "viewer")` + `accounts.addAccount`, trong một `transaction`.
  - PATCH `locked=1`, đổi mật khẩu, DELETE đều gọi `dropSessions`.
  - Kiểm tra quyền khi PUT chương: dựa trên catalog.
  - Đếm `books`/`chapters` cũng dựa trên catalog, để quyền cũ không được tính.
- [ ] **Step 4: Chạy** `pytest tests/account tests/app`. Expected: PASS.
- [ ] **Step 5:** Không commit. Ghi ledger.

### Task 4: Translate cho tài khoản lớp

**Files:**
- Modify: `src/code/translate/api.py`, `src/code/translate/service.py` (bỏ `canRead`, thêm các bản lọc)
- Test: `tests/translate/test_class_access.py`

**Interfaces:**
- Consumes: `access.accessOf/canRead/canImage/booksOf` (Task 1), `get_con`.
- Produces:
  - `service.listForClass(settings, books: dict) -> list[dict]`: mỗi cuốn được cấp còn tồn tại cho ra `{year, title, stem, kind, chapters: <số chương được cấp>, ready: <số chương được cấp có done/ hoặc docx/>}`.
  - `service.detailForClass(settings, year, title, keys: frozenset) -> dict`: trả `{year, title, stem, kind, chapters: [{key, title, steps: {done, docx}, reader}]}`, chỉ gồm chương được cấp, `reader` ∈ `"done" | "docx" | None`.
  - `service.readChapter(settings, year, title, key, raw: bool = True)`: khi `raw=False` mà chỉ có `md/` thì raise `Missing("Chương này chưa có bản để đọc")`.

- [ ] **Step 1: Viết test hỏng.** Fixture: client của admin như `tests/translate/test_api.py`. Tạo cuốn `X` bằng POST `/api/translate/books`. Viết `trans/docx/X_01.docx` bằng helper `simpleDocx` trong `tests/slide/test_pipeline.py` (import lại). Viết thêm `trans/md/02.md`. Admin tạo tài khoản lớp qua `/api/account`, cấp `01` và `02`, rồi đăng nhập tài khoản lớp ở client thứ hai.
  - `test_class_sees_only_granted_books`: tạo thêm cuốn `Y` không cấp. GET `/books` chỉ có `X`, `chapters == 2`, `ready == 1`.
  - `test_class_detail_hides_admin_fields`: GET detail không có các khoá `source`, `options`, `source_ok`. Chương là `["01", "02"]` (`preface` không có). `reader` của `02` là None.
  - `test_class_reads_granted_docx_only`: `01` trả 200, `source == "docx"`. `02` (chỉ có md thô) trả 404 với detail "Chương này chưa có bản để đọc". `preface` trả 403.
  - `test_class_image_rule`: tạo `trans/read/img/01.1.jpg` và `img/preface.1.jpg`. `01.1.jpg` trả 200, `preface.1.jpg` trả 403.
  - `test_class_without_learn`: PATCH `is_learn=false`. `/books`, detail và chương đều trả 403.
  - `test_class_admin_routes_forbidden`: POST `/books`, GET `/suggest`, `/source`, `/outline`, PUT `/chapters`, POST/DELETE review, POST `/open`, GET `/api/queue` đều trả 403.
  - Giữ `test_viewer_forbidden` cũ: viewer tự đăng ký vẫn nhận 403 ở mọi route trên.
- [ ] **Step 2: Chạy.** Expected: FAIL (403 ở `/books` của tài khoản lớp).
- [ ] **Step 3: Viết code.**
  - Đổi `books`, `detail`, `chapter`, `img` sang `needUser` + `con`. Admin giữ nguyên đường cũ.
  - Tài khoản lớp thì lọc qua `booksOf(acc, lecture=False)`. Không có quyền thì `Forbidden("Tài khoản này chưa được đọc bản dịch")`.
  - Hàm `readable()` trong `api.py` dùng `access`.
- [ ] **Step 4: Chạy** `pytest tests/translate tests/account`. Expected: PASS.
- [ ] **Step 5:** Không commit. Ghi ledger.

### Task 5: Slide cho tài khoản lớp

**Files:**
- Modify: `src/code/slide/api.py`, `src/code/slide/service.py`
- Test: `tests/slide/test_class_access.py`

**Interfaces:**
- Consumes: `access.accessOf/canView/canPptx/booksOf(lecture=True)`.
- Produces:
  - `service.listForClass(settings, books) -> list[dict]`: mỗi cuốn cho ra `{year, title, stem, chapters, ready}`, với `ready` là số chương được cấp có PDF.
  - `service.detailForClass(settings, year, title, keys) -> dict`: trả `{year, title, stem, chapters: [{key, title, steps: {pptx, pdf}, slides, updated}]}`.
  - `service.slides(...)`: khi trả cho tài khoản lớp thì bỏ khoá `template`.

- [ ] **Step 1: Viết test hỏng.** Dùng `makeBook` trong `tests/slide/test_api.py` (có `01.pptx`), cộng thêm `slide/pdf/X_01.pdf`. Tạo tài khoản lớp và cấp `01`.
  - `test_class_lists_and_views_granted`: `/books` trả `[X]` với `ready == 1`. Detail chỉ có chương `01`, không có các khoá `template`, `templates`, `model`. GET `/slides` của `01` trả 200 và không có `template`. GET `/pdf` trả 200 inline.
  - `test_class_pptx_needs_flag`: PPTX trả 403. Sau PATCH `can_pptx=true` thì 200 attachment.
  - `test_class_ungranted_chapter_forbidden`: `/slides`, `/pdf`, `/pptx` của `02` đều trả 403.
  - `test_class_without_lecture`: PATCH `is_lecture=false`. `/books` trả 403. Translate vẫn đọc được (nối với Review Focus 5).
  - `test_class_open_forbidden`: POST `/open` trả 403.
- [ ] **Step 2: Chạy.** Expected: FAIL.
- [ ] **Step 3: Viết code.** Làm giống Task 4. Thông báo 403: "Tài khoản này chưa được xem slide". Riêng PPTX: "Tài khoản này chưa được tải PPTX".
- [ ] **Step 4: Chạy** `pytest tests/slide tests/account`. Expected: PASS.
- [ ] **Step 5:** Không commit. Ghi ledger.

### Task 6: Web — thẻ chức năng theo loại tài khoản

**Files:**
- Create: `src/code/app/web/js/shell/areas.js`, `tests/web/areas.test.mjs`
- Modify:
  - `src/code/app/web/js/store.js`: `isClass()`, comment `user`.
  - `src/code/app/web/js/main.js`: `renderArea`, `showUser`.
  - `src/code/app/web/index.html`: `#areas` bỏ `admin-only`, ẩn hay hiện bằng JS.

**Interfaces:**
- Produces:
  - `areasFor(user) -> string[]`: admin → cả năm thẻ. Lớp → `["management", ...(learn ? ["translate"] : []), ...(lecture ? ["slide"] : [])]`. Viewer → `["management"]`.
  - `startArea(user, saved) -> string`: `saved` nếu nằm trong `areasFor(user)`. Nếu không: tài khoản lớp vào `"translate"` khi được đọc, không thì `"slide"`, không thì `"management"`. Admin và viewer vào `"management"`.
  - `isClass()` trong `store.js`.

- [ ] **Step 1: Viết test hỏng** `tests/web/areas.test.mjs`:
  - admin có 5 thẻ;
  - viewer có `["management"]`;
  - lớp có `learn=false, lecture=true` thì có `["management", "slide"]`, và `startArea(u, "translate") === "slide"`;
  - lớp có cả hai quyền, chưa lưu thẻ nào thì `startArea === "translate"`.
- [ ] **Step 2: Chạy** `node --test tests/web/areas.test.mjs`. Expected: FAIL (thiếu module).
- [ ] **Step 3: Viết code.**
  - `renderArea` dùng `areasFor(state.user)` thay cho `isAdmin() && AREAS.includes`. Khi đăng nhập, chọn thẻ đầu tiên bằng `startArea`.
  - `#areas` ẩn khi chỉ có một thẻ. Mỗi nút ẩn nếu không nằm trong danh sách.
  - Nhãn vai trò: "Lớp" khi `kind === "class"`.
- [ ] **Step 4: Chạy** `node --test tests/web/*.test.mjs` và `node --check` các file đã sửa. Expected: PASS.
- [ ] **Step 5:** Không commit. Ghi ledger.

### Task 7: Web — chế độ chỉ xem trong Translate và Slide

**Files:**
- Modify:
  - `src/code/app/web/js/translate/list.js`, `translate/book.js`, `translate/reader.js` (nếu có nút chỉ admin dùng);
  - `src/code/app/web/js/slide/list.js`, `slide/book.js`, `slide/viewer.js`.

**Interfaces:**
- Consumes: `isClass()`, `state.user.pptx` (Task 6). Hình dạng JSON của `listForClass/detailForClass` (Task 4, Task 5).

- [ ] **Step 1: Viết code** (đây là phần giao diện, được kiểm bằng trình duyệt ở Task 9). Khi `isClass()`:
  - **Danh sách:** không vẽ khung hàng đợi (`renderQueue`), không có nút "+ Dịch sách mới". Thẻ sách hiện "N chương được xem, M chương đã có bản đọc" (Slide: "đã có PDF") thay cho các thanh tiến độ. Lời dẫn của Slide đổi thành câu cho sinh viên.
  - **Một cuốn:** không có thanh thẻ Đọc/Xử lý. Luôn mở vào `read` (Translate) hoặc `view` (Slide), kể cả khi `view.tab === "process"` được nhớ từ trước. Dòng phụ chỉ là `${year}, ${n} chương`. Không có cảnh báo `source_ok`.
  - **Trình xem slide:**
    - không có "Xuất PDF", không có dòng `pdf_stale`;
    - meta không hiện template;
    - "Tải PPTX" chỉ hiện khi `state.user.pptx`;
    - chương chưa có PDF hiện "Chương này chưa có PDF.", không có nút nào.
  - **Danh sách chương:** chương được cấp mà chưa có nội dung thì hiện mờ, với tooltip "Chưa có". Phần này đã có sẵn (`disabled: !c.reader` / `!c.steps.pptx`).
- [ ] **Step 2: Chạy** `node --check` từng file đã sửa và `node --test tests/web/*.test.mjs`. Expected: PASS.
- [ ] **Step 3:** Không commit. Ghi ledger.

### Task 8: Web — trang Account

**Files:**
- Create: `src/code/app/web/js/account/index.js` (trang, bảng tài khoản), `src/code/app/web/js/account/grants.js` (bảng cấp chương), `src/code/app/web/js/account/api.js`, `src/code/app/web/css/account.css`, `tests/web/accountgrants.test.mjs`
- Modify:
  - `src/code/app/web/js/main.js`: `area === "account"` gọi `renderAccount`.
  - `src/code/app/web/index.html`: link CSS và `<main id="account-page">`.
  - `src/code/app/web/js/shell/soon.js`: bỏ mục account.

**Interfaces:**
- Consumes: các route `/api/account/*` (Task 3).
- Produces, các hàm thuần trong `grants.js` (test được bằng node):
  - `grantText(n_books, n_chaps) -> string`: `"2 sách, 7 chương"`, và `"Chưa cấp"` khi bằng 0.
  - `pickedSet(chapters) -> Set<string>`: khoá là `"year/title/key"`.
  - `toPayload(set) -> {chapters: [{year, title, key}]}`. Tách khoá bằng `/` không an toàn khi tên sách có `/`, nên `pickedSet` dùng `JSON.stringify([year, title, key])` làm khoá.
  - `bookState(book, set) -> "all" | "some" | "none"`: dùng cho ô "Chọn hết".

- [ ] **Step 1: Viết test hỏng** `tests/web/accountgrants.test.mjs`:
  - `grantText(0, 0) === "Chưa cấp"`, `grantText(2, 7) === "2 sách, 7 chương"`;
  - `toPayload(pickedSet(x))` trả lại đúng `x`, kể cả tên sách có `/` và `'`;
  - `bookState` đúng ở cả ba trường hợp.
- [ ] **Step 2: Chạy.** Expected: FAIL (thiếu module).
- [ ] **Step 3: Viết code** theo bố cục đã duyệt trong spec, mục "Trang Account" và "Bảng cấp chương".
  - Công tắc lưu ngay bằng PATCH, có toast. Lỗi thì đặt ô về trạng thái cũ.
  - "Tạo tài khoản lớp" là một form nhỏ (tên, mật khẩu, nút tạo).
  - "Đổi mật khẩu" hỏi mật khẩu mới.
  - "Khoá" / "Mở khoá": dòng đang khoá thì mờ đi, có nhãn "Đang khoá".
  - "Xoá" hỏi `confirm`, nêu tên tài khoản.
  - Bảng cấp chương: cuốn đang có quyền thì mở sẵn; "Chọn hết" / "Bỏ hết" theo từng cuốn; "Lưu" gọi PUT; đóng khi chưa lưu thì hỏi lại.
  - Dùng các token của `app.css`, nên nền sáng và nền tối tự theo.
- [ ] **Step 4: Chạy** `node --test tests/web/*.test.mjs` và `node --check`. Expected: PASS.
- [ ] **Step 5:** Không commit. Ghi ledger.

### Task 9: Kiểm tra trên trình duyệt và tài liệu

**Files:**
- Create: `guide/account/account.md`
- Modify: `guide/management/lib_flow/10-tai-khoan-phan-quyen.md`, `guide/trans/translate.md`, `guide/slide/slide.md`, `READBOOK/.claude/CLAUDE.md` (dòng "Viewer chỉ xem…"), `guide/account/step/15_app_account.md` (thêm mục "Đã làm, và chỗ khác thiết kế"), memory `readbook-app-plan.md`

- [ ] **Step 1: Kiểm tra trên Edge headless.**
  - Dùng server tạm cổng 8767 trên bản sao của một cuốn trong scratchpad (giống `run_shots.sh`), database management mới, mật khẩu admin ngẫu nhiên chỉ nằm trong biến môi trường của shell.
  - Admin: tạo tài khoản `lop-thu`, cấp hai chương, bật rồi tắt công tắc, mở bảng cấp chương.
  - `lop-thu`: thanh chức năng chỉ có Management, Translate, Slide. Translate → danh sách một cuốn → Đọc đúng 2 chương, không có Xử lý hay hàng đợi. Slide → Xem, PDF hiện được, không có Tải PPTX. Bật `can_pptx` rồi tải lại thì có Tải PPTX.
  - Admin khoá `lop-thu` thì trang của `lop-thu` về màn hình đăng nhập ở request kế tiếp.
  - Không có lỗi JavaScript. Chụp ảnh trang Account ở 1536 và 1920, nền sáng và nền tối.
  - Xoá profile Edge. Xoá những dòng log tạm nào đã ghi vào `logs/` thật.
- [ ] **Step 2: Viết và sửa tài liệu** như phần "Tài liệu" của spec.
- [ ] **Step 3: Chạy cả bộ test** `pytest` (toàn bộ) và `node --test tests/web/*.test.mjs`. Expected: toàn bộ PASS. Ghi kết quả vào ledger.
- [ ] **Step 4:** Không commit. Ghi ledger. Sau đó review cả nhánh bằng reviewer mới (model mạnh nhất), theo `superpowers:executing-plans`.
