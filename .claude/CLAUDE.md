# CLAUDE.md — Quy tắc đặt tên code (đã thêm)

## Quy tắc đặt tên (áp dụng cho tất cả code mới)

### 1. Tên hàm
- Phải dùng **camelCase**
- Ví dụ: `handlePdf`, `parseArgs`, `extractTextFromPage`

### 2. Tên biến
- Phải dùng **snake_case**
- Ví dụ: `total_pages`, `column_width`, `text_content`

### 3. Độ dài
- Tên hàm, biến **không quá 15 ký tự**
- Biến vòng lặp **rút gọn tối đa**, không quá 5 ký tự
- Ví dụ: `i`, `p`, `c`, `w`, `n` thay vì `page_num`, `column`, `word`

### 4. Quy tắc áp dụng
- Áp dụng cho tất cả file mới tạo
- Không áp dụng cho file đã tồn tại trừ khi refactor
- Nếu tên dài hơn 15 ký tự → phải rút gọn

## Web app: `src/code/app` (dùng chung) + `src/code/management` (thư viện sách) + `src/code/translate` (dịch)

Đọc trước khi sửa: `guide/management/guide_lib.md` (cách dùng) và `guide/management/lib_flow/` (từng file, từng hàm).

- **Chạy:**
  - App: `KAHs_lib.bat`, hoặc `.venv\Scripts\python -m app serve`.
  - Test: `.venv\Scripts\python -m pytest` (`tests/app`, `tests/management`, `tests/translate`, `tests/slide`, `tests/utils`; `tests/web` là test JS chạy qua Node).
  - Thiết kế đợt chuyển cấu trúc + Translate: `guide/trans/step/12_app_translate.md` và `12_app_translate_plan.md`.
- **Một project:**
  - Dùng chung `.venv`, `requirements.txt`, `pyproject.toml`, `tests/`, `guide/`, `config/app.toml`.
  - Không tạo `.gitignore`, `README`, venv hay `CLAUDE.md` riêng trong `src/code/*`.
  - Chỉ có `READBOOK/.gitignore`.
- **Dùng lại code READBOOK, không viết lại:**
  - Gọi model qua `src/code/utils/llm.py` (`makeBackend`, `QuotaError`); ghi log qua `utils/runlog.RunLog`.
  - Prompt nằm trong `src/instructions/` (`book_summary.md`, `book_path.md`).
- **Dữ liệu:**
  - Sách ở `BOOKS/`; `BOOKS/adds/` là inbox, xử lý bằng `services/ingest.py` (`python -m app ingest` hoặc trang Quản trị). Không xoá file: trùng thì chuyển sang `BOOKS/adds/_trung/`.
  - Mỗi cuốn có một file summary `data/management/summaries/<stem>.md`; mỗi nhánh có một file lộ trình `data/management/paths/<nhánh>.md`. Hai loại file này là nguồn của nội dung.
  - `data/management/library.db` và `covers/` là file sinh ra, git bỏ qua.
- **Quy tắc không phá:**
  - Tối đa 5 lĩnh vực mỗi cuốn và tối đa 3 cấp. Giữ ở cả `db/*.sql` lẫn `config.py`.
  - Đổi schema thì thêm `migrate_00N.sql` vào `db/connection.py:MIGRATIONS`.
  - Chỉ có **một** admin. Viewer chỉ xem, không mở file, không sửa (`api/routes.py`: `needUser` / `needAdmin`).
  - Pipeline (`src/code/pipeline/`: `command.py`, `run.py`, `service.py`; trang `js/pipeline/`): lượt `kind: "pipeline"` của hàng đợi chung chạy dịch 1-4 → duyệt (skip | wait) → slide 1-5 trong một process; không bao giờ `--overwrite`, không chép `docx/` sang `done/`. Thiết kế: `guide/pipeline/step/17_app_pipeline.md`.
  - Terminology (`src/code/terminology/`, trang `js/terminology/`, giai đoạn A không AI): sổ tay `data/terminology/notes/<stem>.md` là nguồn (app chỉ điền `key` trống, không đổi chữ khác; lưu kèm `hash`, file đổi nơi khác → 409); `db/terminology.db` dựng lại được từ file (không chứa định nghĩa); key = sha1(NFC, chữ thường, bỏ khoảng trắng và '-')[:10]; gộp tay ở `merges.json` (`gop` / `khong_gop`); mọi thay đổi vào `logs/changes-YYYY-MM.log`; lượt `kind: "term"` (year `terms`, title `Thuật ngữ`, steps 1/2/12) — một lượt mỗi lúc; chỉ đọc `BOOKS/`, không lấy thuật ngữ từ mục lục. Thiết kế: `guide/terminology/step/18_app_terminology.md`, hướng dẫn: `guide/terminology/terminology.md`. Giai đoạn B (bước 4, AI): `run.py -s 4` viết `terms/<key>.md` (`write.py`, `excerpt.py`, `termfile.py`; mục `ban` không bị ghi đè; file đã có thì bỏ qua); trang học `js/terminology/study.js`.
  - Tài khoản lớp (Account, migrate_010: `accounts`, `account_chapters`) chỉ đọc / xem slide các chương được cấp. Mọi route Translate / Slide hỏi quyền qua **một** chỗ, `app/services/access.py`; tài khoản lớp không bao giờ nhận bản `md/` thô, `source`, `options`, template. Thiết kế: `guide/account/step/15_app_account.md`.
  - `scanner.sync` không xoá gì khi `BOOKS/` trống.
  - `summarize` không ghi đè cuốn có `meta_by = 'ban'` (admin đã sửa) hoặc `reviewed = 1` (admin đã duyệt, migrate_009, PATCH `source`); cuốn `ban` còn trống tóm tắt thì chỉ điền phần trống (`keepEdits()`); `paths` không ghi đè nhánh có `by = 'ban'` trừ khi `--force`.
  - Lộ trình không có vòng lặp: mọi mũi tên đi qua `paths.dropCycles()` (LLM, file `.md`, admin).
  - Công cụ của trang Quản trị chạy qua `services/jobs.JobRunner`: một job một lúc, kết nối SQLite riêng.
- **Mật khẩu:** không bao giờ ghi mật khẩu admin vào file, code hay tài liệu. Đổi bằng `python -m app set-admin admin`.
- **Tài liệu:**
  - Viết tiếng Việt, giữ thuật ngữ tiếng Anh.
  - Sửa code thì cập nhật trang tương ứng trong `guide/management/lib_flow/`.
  - Đổi trang Quản trị hoặc cách khởi chạy thì cập nhật `guide/management/lib_admin.md` / `guide/management/lib_start.md` (chia sẻ LAN, firewall: `guide/management/lib_lan.md`).
  - Đổi giao diện thì chụp lại ảnh bằng `node guide/management/lib_flow/capture-docs.mjs` (cần biến `LIB_ADMIN_PASS`).
- **Đánh dấu sách** (`book_marks`, migrate_007): dữ liệu riêng của admin như `status`/`note` (`PRIVATE` trong routes, viewer nhận `null`); không đổi `meta_by`. Định nghĩa ở `web/js/marks.js` và `config.MARKS`.
- **Lộ trình riêng:** `services/workspace.py` + `repositories/custom_paths.py` (migrate_005), file `data/management/paths/custom/<slug>.md` là nguồn. Bảng kéo thả `components/pathBoard.js` trên trang Quản trị: kéo thẻ sang cột = đổi cấp **của cuốn sách** (PATCH level, `meta_by='ban'`); kéo từ chấm tròn = nối mũi tên. Cấp độ hiển thị: Cơ bản / Trung cấp / Chuyên sâu (khoá vẫn `co_ban`/`trung_cap`/`nang_cao`; `LEVEL_KEYS` đọc cả tên cũ).
- **Lĩnh vực:** tên tiếng Anh, 23 lĩnh vực lớn trong 5 nhóm (`[Nhóm]` trong `data/management/taxonomy.txt`, cột `fields.grp`). `seed()` chỉ thêm; đổi tên/xoá/chuyển lĩnh vực có sách phải qua `python -m app retaxonomy` + `taxonomy_map.txt`. Lĩnh vực trống bị ẩn trên giao diện (`shownRoots`/`shownChildren`) nhưng vẫn nằm trong danh sách hợp lệ cho LLM. Thiết kế: `guide/management/step/02_taxonomy_en.md`.
- **Giao diện (ribbon, 19_app_ui):** khu → nhóm (một vùng = một trang) → nút (focus một phần của trang) khai báo ở `web/js/shell/modules.js`; mỗi khu đăng ký trang qua `registerPage` (`js/pages.js`). Đầu trang luôn dùng `shell/hero.js` (`hero`, `statChip`; trang một cuốn dùng `parts/bookHero.js`). Code mới: mỗi file một việc (~200 dòng), phần thuần (không DOM) tách riêng và có test `tests/web/*.test.mjs`; dùng lại `parts/` (cây chuyên đề, popover, biểu đồ, drawer) thay vì viết lại. Thiết kế: `guide/app/step/19_app_ui.md`.
- **Mục lục duyệt được:** `data/management/toc/<stem>.md` (`services/tocedit.py`, `/api/admin/toc`); chưa duyệt thì dùng bookmark, đã duyệt thì cửa sổ sách và sổ tay thuật ngữ dùng bản này.
- **Sửa cây lĩnh vực trong app:** `POST /api/admin/fields/apply` (`services/fieldtree.py` kiểm hết rồi mới làm, `fieldedit.py` sao lưu → DB → `taxonomy.txt` → file tóm tắt → file lộ trình → `field_style.json` → `logs/fields-YYYY-MM.log`). Vẫn giữ `retaxonomy` cho việc chuyển cả cây theo map.
- **Đổi tên một cuốn:** `python -m app rename-book <stem|id> "<tên mới (năm)>"` (`services/rename.py`): đổi file trong BOOKS rồi database, tóm tắt, mục lục, lộ trình, Terminology (không sao lưu: lỗi giữa chừng thì tự đổi lại). Đừng đổi tên file sách bằng tay khi đã có tóm tắt/lộ trình: lần quét sau sẽ coi là sách mới.
- **Mở PDF bằng pymupdf luôn dùng `with … as doc`:** Windows khoá file đang mở (không đổi tên/chuyển được).
- **Tên hàm:** code cũ của library theo PEP 8. File mới (`auth.py`, `toc.py`, `summary.py`, `users.py`, `paths.py`, `ingest.py`, `jobs.py`, `links.py`…) theo quy tắc camelCase ở trên.