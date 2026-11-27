# Tab "Cấp chương" Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Thay hộp thoại cấp chương bằng tab "Cấp chương" của trang Account, có hai cách xem (Theo lớp / So sánh các lớp) dùng chung một bản chưa lưu.

**Architecture:** Chỉ sửa web. Các hàm thuần (lọc, tìm, thêm/bớt, đoạn Shift, trạng thái một cuốn) nằm trong `js/account/picks.js`, có test bằng node. Giao diện tab nằm trong `js/account/grants.js`. `js/account/index.js` dựng hai tab. API giữ nguyên: `GET /api/account/catalog`, `GET/PUT /api/account/accounts/{id}/chapters`, `GET /api/account/accounts`.

**Tech Stack:** vanilla JS ES modules, `node --test`, CSS dùng token của `app.css`.

**Spec:** `guide/account/step/16_grants_tab.md` (nối tiếp `15_app_account.md`)

## Global Constraints

- Không commit. Không đổi server hay API.
- Tên hàm camelCase, tên biến snake_case hoặc ngắn, tối đa 15 ký tự (`READBOOK/.claude/CLAUDE.md`).
- Khoá của một chương trong tập chọn là `JSON.stringify([year, title, key])`, như `grants.js` hiện nay, vì tên sách có thể chứa `/` hay dấu nháy.
- Tìm kiếm không phân biệt dấu, dùng `fold()` của `utils.js`.
- Bộ lọc: `all | granted | missing`. "Đã cấp" tính theo **bản chưa lưu**.
- Lưu: mỗi lớp có thay đổi gửi một `PUT`. Lớp lỗi thì giữ phần chưa lưu của lớp đó.
- Kiểm tra trên trình duyệt chỉ bằng dữ liệu tạm (scratchpad), xoá profile Edge sau khi chạy.

## Review Focus

1. **Tìm theo tên chương khi tên sách không khớp:** cuốn đó vẫn hiện, tự mở, và chỉ có các chương khớp. Test ở Task 1.
2. **Shift+bấm khi danh sách đang lọc:** chỉ đổi những chương đang hiện nằm giữa hai lần bấm, không đụng chương bị ẩn. Test ở Task 1.
3. **"Chọn hết" khi đang lọc:** chỉ tick các chương đang hiện. Test ở Task 1 (`bookState` và `setMany` trên danh sách đang hiện).
4. **Lưu khi một lớp lỗi** (ví dụ lớp bị xoá ở tab khác): các lớp còn lại vẫn lưu, lớp lỗi giữ phần chưa lưu và báo lỗi. Kiểm ở Task 3 trên trình duyệt.
5. **Tải lại trang khi còn phần chưa lưu:** trình duyệt hỏi lại. Đã lưu hết thì không hỏi. Kiểm ở Task 3 (`beforeunload` chỉ gắn khi có thay đổi).

---

### Task 1: Hàm thuần `js/account/picks.js`

**Files:**
- Create: `src/code/app/web/js/account/picks.js`
- Modify: `tests/web/accountgrants.test.mjs` (import từ `picks.js`, thêm test)

**Interfaces:**
- Produces:
  - `grantText(books, chapters) -> string`, `pickedSet(chapters) -> Set`, `toPayload(set) -> {chapters}` (chuyển nguyên từ `grants.js`)
  - `idOf(year, title, key) -> string`
  - `bookState(book, set, keys = all keys of book) -> "all" | "some" | "none"`: tính trên các khoá chương `keys`
  - `shownBooks(catalog, query, mode, has) -> [{book, chapters, hit}]`:
    - `has(id)` cho biết một chương có đang được cấp không, theo bản chưa lưu;
    - bỏ những cuốn không còn chương nào hiện;
    - `hit` = true khi `query` khớp một chương mà không khớp tên sách (dùng để tự mở cuốn).
  - `diffOf(saved, now) -> {add, del}`: đếm phần tử, cả hai là Set
  - `rangeOf(keys, from, to) -> string[]`: đoạn liền từ `from` đến `to` trong `keys` (thứ tự nào cũng được); thiếu một đầu thì trả `[to]`
  - `setMany(set, ids, on) -> void`

- [ ] **Step 1: Viết test hỏng** trong `tests/web/accountgrants.test.mjs`. Đổi import sang `../../src/code/app/web/js/account/picks.js`; ba test cũ giữ nguyên.
  - `test("search finds chapters by title without accents, book shown with only the hits")`: catalog có `Hands-On RAG` với `01 "Introduction to RAG"` và `03 "Scaling"`. `shownBooks(cat, "scaling", "all", () => false)` cho ra 1 cuốn, chương `["03"]`, `hit === true`. `shownBooks(cat, "hands on", "all", …)` cho ra cả hai chương, `hit === false`. Tên chương tiếng Việt "Giới thiệu" tìm được bằng "gioi thieu".
  - `test("granted / missing filter follows the unsaved picks")`: `has` trả true cho `01` thì `"granted"` cho `["01"]`, `"missing"` cho `["03"]`. Cuốn không còn chương nào hiện thì bị bỏ.
  - `test("diff counts adds and removals")`: `diffOf(new Set(["a","b"]), new Set(["b","c","d"]))` bằng `{add: 2, del: 1}`.
  - `test("shift range is the shown chapters between two clicks, either direction")`: `rangeOf(["01","02","03","04"], "03", "01")` bằng `["01","02","03"]`; `rangeOf(keys, null, "02")` bằng `["02"]`; `rangeOf(keys, "09", "02")` bằng `["02"]`.
  - `test("book state counts only the given chapters")`: cuốn có `01`, `02`, chỉ `01` được tick. `bookState(book, set, ["01"])` là `"all"`; `bookState(book, set)` là `"some"`.
- [ ] **Step 2: Chạy** `node --test tests/web/accountgrants.test.mjs`. Expected: FAIL (thiếu `picks.js`).
- [ ] **Step 3: Viết `picks.js`.** Chuyển ba hàm cũ từ `grants.js` sang. `shownBooks` so khớp bằng `fold()` trên tên sách, và trên `"<key> <title>"` của chương. `picks.js` chỉ import `fold` từ `../utils.js`.
- [ ] **Step 4: Chạy** `node --test tests/web/*.test.mjs`. Expected: PASS.
- [ ] **Step 5:** Không commit. Ghi ledger.

### Task 2: Tab "Cấp chương" với hai cách xem

**Files:**
- Rewrite: `src/code/app/web/js/account/grants.js` (bỏ hộp thoại; export `renderGrants`)
- Modify: `src/code/app/web/js/account/index.js` (hai tab; nút "Cấp chương" chuyển tab), `src/code/app/web/css/account.css`

**Interfaces:**
- Consumes: `picks.js` (Task 1), `aapi.catalog/list/grants/setGrants` (`js/account/api.js`).
- Produces:
  - `renderGrants(el, { focusId = null } = {}) -> Promise<void>`:
    - nạp catalog, các tài khoản lớp, và chương đã cấp của từng lớp;
    - bản chưa lưu `pending: Map<id, Set>` nằm ở mức module, nên còn nguyên khi rời trang rồi quay lại;
    - `saved: Map<id, Set>` nạp lại sau mỗi lần lưu.
  - `hasUnsaved() -> boolean`: dùng cho `beforeunload`.
  - `index.js`:
    - `renderAccount(el)` vẽ thanh tab `[Tài khoản] [Cấp chương]`, nhớ tab qua `storage` khoá `"accountTab"`;
    - nút "Cấp chương" ở mỗi dòng gọi `showTab("grants", id)`.
  - Cách xem được nhớ qua `storage` khoá `"grantsView"` (`"class" | "compare"`).

- [ ] **Step 1: Viết `grants.js`** theo bản phác và mục "Chi tiết" của spec:
  - **Thanh trên:**
    - chuyển cách xem: `seg` hai nút;
    - ô tìm (`type=search`, giữ chữ đang gõ khi vẽ lại);
    - bộ lọc ba nút: Tất cả, Đã cấp, Chưa cấp;
    - Mở hết, Thu hết.
  - **Thanh lưu:** "Chưa lưu: a (+2 −1), b (+1)" hoặc "Đã lưu hết"; nút "Bỏ thay đổi" và "Lưu" chỉ bật khi có thay đổi.
  - **Theo lớp:**
    - cột trái là các nút lớp, mỗi nút có số chương theo bản chưa lưu và nhãn "khoá" nếu đang khoá;
    - bên phải mỗi cuốn là một `details`, có số "đã chọn / tổng", "Chọn hết" và "Bỏ hết" trên các chương đang hiện;
    - bấm cả dòng là tick; Shift+bấm dùng `rangeOf` trên các khoá chương đang hiện của cuốn đó.
  - **So sánh:**
    - `table` có cột đầu dính bên trái (`position: sticky`): khoá, tên, dịch/slide;
    - mỗi cột là một lớp, đầu cột ghi tên lớp và số chương;
    - dòng cuốn có ô tick ba trạng thái theo từng lớp (`indeterminate` khi "some");
    - dòng chương có ô tick; Shift+bấm theo từng cột lớp.
  - **Mở / thu:** cuốn mở khi người dùng mở, khi có chương được cấp lúc nạp, hoặc khi `hit` lúc đang tìm. Trạng thái mở nhớ trong một Set ở mức module.
  - **Lưu:**
    - `Promise.allSettled` các `PUT` của những lớp có `diffOf` khác 0;
    - lớp thành công thì `saved = pending`;
    - lớp lỗi thì toast tên lớp và lỗi, giữ phần chưa lưu;
    - xong thì vẽ lại.
  - **Vẽ lại:** chỉ vẽ lại vùng nội dung và thanh lưu, không vẽ lại ô tìm (giữ con trỏ), và giữ vị trí cuộn.
- [ ] **Step 2: Sửa `index.js`.**
  - Thêm thanh tab, `showTab(name, focusId)`.
  - Tab Tài khoản vẫn là bảng hiện nay; nút "Cấp chương" chuyển tab.
  - Gắn `window.addEventListener("beforeunload", …)` một lần, gọi `preventDefault()` khi `hasUnsaved()`.
  - Sau khi tạo hoặc xoá tài khoản thì bỏ phần chưa lưu của tài khoản đã xoá.
- [ ] **Step 3: CSS:** tab, lưới hai cột của cách xem Theo lớp (cột trái khoảng 220px), bảng so sánh có cột dính và cuộn ngang, dòng bấm được, cả nền sáng lẫn tối dùng token. Trang Account rộng như Translate và Slide: thêm `account` vào luật `--page: 1760px` trong `translate.css`, hoặc đặt luật riêng trong `account.css`.
- [ ] **Step 4: Chạy** `node --check` cho `grants.js`, `index.js`, `picks.js`, và `node --test tests/web/*.test.mjs`. Expected: PASS.
- [ ] **Step 5:** Không commit. Ghi ledger.

### Task 3: Kiểm tra trên trình duyệt và tài liệu

**Files:**
- Modify: `guide/account/account.md` (mục 3 viết lại cho tab), `guide/account/step/16_grants_tab.md` (thêm "Đã làm")
- Scratch: `scratchpad/check_grants.mjs`, `scratchpad/run_grants.sh` (dựa trên `check_account.mjs` / `run_acc.sh`)

- [ ] **Step 1: Kiểm tra trên Edge headless,** server tạm cổng 8767 trên dữ liệu tạm, database mới. Admin tạo hai lớp qua API, rồi trên giao diện:
  1. Tab Cấp chương, cách xem Theo lớp, chọn lớp 1. Tìm "scaling", chỉ hiện chương 03. Tick chương đó.
  2. Xoá ô tìm. Bấm 01 rồi Shift+bấm 04, thấy 01–04 được tick.
  3. Lọc "Đã cấp": chỉ hiện các chương đã tick.
  4. Chuyển sang So sánh: cột lớp 1 khớp; tick ô đầu cuốn của lớp 2.
  5. "Chưa lưu" ghi đúng số cho cả hai lớp. Bấm Lưu, rồi kiểm qua API rằng cả hai lớp đã được lưu đúng.
  6. Bấm nút "Cấp chương" ở tab Tài khoản thì mở tab Cấp chương, chọn sẵn lớp đó.
  - Không có lỗi JS. Chụp ảnh Theo lớp và So sánh ở 1536 và 1920, nền sáng và nền tối. Xoá profile Edge.
- [ ] **Step 2: Viết tài liệu.** `account.md` mục 3: tab, hai cách xem, tìm, lọc, Shift, Lưu một lần. Thêm mục "Đã làm" vào spec 16.
- [ ] **Step 3: Chạy cả bộ test** `pytest` và `node --test tests/web/*.test.mjs`. Expected: PASS. Ghi ledger. Sau đó review cả phần thay đổi bằng reviewer mới.
