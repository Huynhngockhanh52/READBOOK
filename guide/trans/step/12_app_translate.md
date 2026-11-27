# 12. Ba chức năng Management / Translate / Slide, và trang Translate

Ngày: 2026-11-14. Trạng thái: **thiết kế, chờ duyệt**. Chưa có code nào được sửa.

## Yêu cầu (lời anh/chị)

- "Đây chỉ là bước 1 của sách tôi thôi, đây chỉ đang quản lý." → nối phần dịch vào app để quản trị.
- "Tôi sẽ không sử dụng classification để đánh thư mục nữa mà sẽ sử dụng `data/year/<Tên sách>` để chứa dữ liệu. Mỗi sách sẽ có `trans/` và `slide/`."
- "Quản trị chỉ nên quản lý công cụ sách. Thêm chức năng Translate (Learning) và Slide (Lecture). Chức năng hiện tại thành Management."
- "Sau khi dịch có thư mục md, có thể push nó lên thành các chương để học. Slide cũng thế, có thể xem qua slide nếu có khung embedding."
- "Sẽ có một chức năng là pipeline, cho tùy biến tất cả từ lúc thêm cuốn sách vào, chạy dịch, tạo slide."
- "Hiện tại cứ xây Translate trước."
- "Chuyển code của library vào `src/code`, có thể sửa thành management cho dễ quản lý code."
- "Viewer chỉ có một vài viewer có cột `is_learn` được cho phép đọc và `is_lecture` được cho phép xem slide thôi, các viewer khác không cho phép."
- "Sau này tôi sẽ có một trang quản trị về các sách mà viewer được đọc, admin sẽ chỉ định. Khi lên lớp, tôi sẽ yêu cầu kết nối chung một mạng Wi-Fi và giao một tài khoản cho các sinh viên xem bài giảng và slide chỉ định."
- "Tôi cần trang quản trị: chọn sách, chọn chương cho phép xem; có cột `is_sv`, đăng ký thì tôi sẽ cấp phép; nằm trong trang quản trị người dùng, là một chức năng lớn nữa."
- "Tôi nghĩ sẽ có một web khác tương tự như này, cho phép sinh viên vào xem, nên không cần thiết kế nó sớm. Tức một module khác."
- "Tạo một bảng trong db là `accounts` để quản lý. Hiện tại cứ viết translate cho tốt đã."
- "Trong thư mục guide sẽ có 5 thư mục chính là management, account, trans, slide, pipeline."

## Mục tiêu

1. **Một app web** có các chức năng **Management**, **Translate**, **Slide**, **Pipeline**, **Account**. Đợt này chỉ xây Translate. Slide, Pipeline, Account mới có chỗ trên menu.
2. **Dịch sách lấy thẳng từ thư viện.** Không còn chép sách sang `data/ROOT` hay khai báo `classification`. Mỗi cuốn dịch có một thư mục `data/<năm>/<Tên sách>/`.
3. **Đọc bản dịch theo chương ngay trên web** để học. Admin chạy và quản lý việc dịch trên cùng trang đó. Đợt này chỉ admin dùng Translate.
4. **Code dễ quản lý:** mỗi chức năng là một gói Python trong `src/code/`.
5. **Tài liệu chia theo chức năng:** `guide/management/`, `guide/account/`, `guide/trans/`, `guide/slide/`, `guide/pipeline/` (đã chuyển ngày 2026-11-14).

## Không làm trong đợt này

- Trang Slide (xem slide nhúng trên web) và trang Pipeline. Hai trang này chỉ hiện "Sắp có".
- **Account** và **trang cho sinh viên**: làm sau, thiết kế riêng. Trang cho sinh viên là **một module web khác**. Account quản lý tài khoản bằng bảng `accounts` trong database (`is_sv`, `is_learn`, `is_lecture`, sách và chương được xem). Đợt này không tạo bảng đó.
- Không đổi cách dịch: các bước 1–4, prompt và model giữ nguyên.
- Không thêm bảng database cho phần dịch.
- Không HTTPS, không nhiều admin.

## Không được xảy ra

- Sửa hay xoá bất kỳ file nào trong `datas/`. Thư mục này chỉ được đọc và chép sang chỗ mới.
- Mất dữ liệu Management khi chuyển thư mục: database, tài khoản, tóm tắt, lộ trình, đánh dấu, trạng thái đọc. Bảo vệ `by: ban` / `reviewed` phải còn nguyên.
- Web tự gọi LLM khi admin chưa bấm **Chạy**.
- Viewer chạy được job, mở được file hay sửa được bất cứ gì.
- Viewer đọc được bản dịch. Đợt này mọi API và trang Translate chỉ dành cho admin.
- Hai process dịch cùng chạy trên một cuốn.

## Quyết định anh/chị đã chọn

1. `data/` cũ đã được đổi tên thành **`datas/`** (686 MB). Thư mục này chỉ còn là nguồn để chuyển dữ liệu sang chỗ mới.
2. **`data/` mới** chứa nội dung của Management và các thư mục sách dịch theo năm.
   - `BOOKS/` vẫn ở ngoài cùng.
   - `logs/` không vào `data/`.
3. Sách dịch nằm ở `data/<năm>/<Tên sách>/`, gồm `trans/` và `slide/`.
   - Sách không rõ năm vào `data/unknown/`.
   - Bỏ `classification`.
4. App có các chức năng **Management**, **Translate (Learning)**, **Slide (Lecture)**, **Pipeline**, **Account**. Làm Translate trước.
5. Code theo **cách B**: `library` đổi tên thành `management`. Phần dùng chung tách ra gói `app`.
6. Web chạy dịch theo **cách T1**: chạy lệnh pipeline trong một process riêng.
7. `tests/` và `logs/` ở gốc, không chuyển vào `src/`.
8. **Quyền xem:** để sau.
   - Sinh viên xem bài qua một module web khác.
   - Account dùng bảng `accounts` (`is_sv`, `is_learn`, `is_lecture`).
   - Đợt này Translate chỉ admin dùng.
10. **Thẻ Đọc: "có done thì dùng done, không có thì dùng docx".**
    - Nguồn đọc lần lượt là `trans/done/` → `trans/docx/` → bản thô `trans/md/` (khi chưa có DOCX nào).
    - DOCX được chuyển sang md kèm **mọi** hình vào `trans/read/<key>.md` + `trans/read/img/`, dùng hàm `mdPart` của `slide/docx2md.py`.
    - File đọc được tạo lại khi DOCX nguồn mới hơn. `slide/md` vẫn chỉ dành cho Slide.
11. **Translate chạy theo hàng đợi:** xếp nhiều lượt (nhiều cuốn, nhiều bước) chạy lần lượt. Hết quota thì cả hàng dừng chờ, admin bấm **Chạy tiếp** khi quota hồi.
12. **Model mặc định:** vẫn là `codex` (như pipeline hiện nay). Lần chạy thử 3 cuốn dùng `claude`.
13. **Chạy thử bằng cách dịch hết 3 cuốn:** *Context Engineering for Multi-Agent Systems* (EPUB), *RAG with Python Cookbook* (EPUB), *Hands-On RAG for Production* (EPUB, chuyển 7 chương đã dịch từ `datas/` rồi dịch tiếp).
9. `guide/` chia thành 5 thư mục: `management/`, `account/`, `trans/`, `slide/`, `pipeline/`. Nội dung không thuộc 5 phần này vào `zother/`, tên file phải ghi rõ nội dung.

## Các cách đã cân nhắc

**Phần dùng chung (server, đăng nhập, database, chạy job, khung giao diện) đặt ở đâu**

| | Cách | Được | Mất |
|---|---|---|---|
| A | Chỉ đổi `library/` → `src/code/management/`; Translate và Slide gắn thêm vào trong đó | Nhanh, ít sửa code | `management/` ôm cả phần chung của 3 chức năng, càng thêm càng rối |
| **B (chọn)** | `src/code/app/` = phần chung; `management/`, `translate/`, `slide/` là các gói ngang hàng | Mỗi chức năng một gói, đúng ý "dễ quản lý" | Lần chuyển đầu phải sửa nhiều import hơn |

**Web chạy dịch thế nào**

| | Cách | Được | Mất |
|---|---|---|---|
| **T1 (chọn)** | Web chạy `python src/code/translate/pipeline.py …` trong một process riêng; log hiện trực tiếp; trạng thái từng chương đọc từ file | Code dịch gần như giữ nguyên; terminal và web cho cùng kết quả; LLM treo hay lỗi không làm sập server; Dừng là tắt process ngay | Dừng giữa chương thì chương đó dịch lại từ đầu (pipeline vốn đã làm vậy) |
| T2 | Gọi hàm dịch ngay trong server | Tiến độ chi tiết hơn | Phải sửa sâu từng bước để dừng được; OCR và PyMuPDF nạp vào server; một lần `claude -p` treo là treo cả job |

## Cấu trúc sau khi làm

```
READBOOK/
  KAHs_lib.bat           đặt PYTHONPATH=src\code, chạy: python -m app serve
  README.md  requirements*.txt  pyproject.toml (pytest: pythonpath = ["src/code"])
  BOOKS/                 sách gốc của thư viện (không đổi chỗ)
  config/                app.toml (đổi tên từ library.toml), env.py, env_split.py (chỉ còn dùng cho bước chuyển dữ liệu)
  data/                  dữ liệu mới, xem mục sau
  datas/                 dữ liệu dịch cũ, chỉ đọc
  logs/                  log các bước (s1..s4, slide1..4, slib, spath) như hiện nay
  guide/  docs/
  tests/
    app/                 đăng nhập, API chung, job runner
    management/          (tests/lib hiện tại)
    translate/  slide/  utils/   (các test đang nằm thẳng trong tests/)
  src/
    instructions/  assets/
    code/
      app/               phần dùng chung: server, đăng nhập, database, job, giao diện web
        __main__.py  cli.py  config.py  errors.py
        db/              connection.py, schema.sql, migrate_002..009.sql (một database chung)
        api/             app.py (tạo FastAPI, gắn router của từng chức năng), auth.py, jobs.py
        services/        auth.py, jobs.py
        repositories/    users.py
        web/             index.html, css/, fonts/, js/{main,api,store,utils}.js
                         js/management/*  (các component hiện tại)   js/translate/*  (mới)
      management/        (library cũ, bỏ phần đã sang app/)
        api.py           router: /api/library, /api/books, /api/admin/* của Management
        schemas.py  services/  repositories/{books,custom_paths,fields,links}.py
      translate/         pipeline.py, core/, pdf/, epub/, ocr/, tools/, suggest.py (đã có)
        workspace.py     mới: thư mục sách theo năm, đọc/ghi book.toml, trạng thái chương
        api.py           mới: router /api/translate/*
        migrate.py       mới: chuyển dữ liệu từ datas/
      slide/             như cũ (đi theo cấu trúc thư mục mới qua utils/bookdir.py)
      utils/             như cũ (llm, runlog, chunk, steps, bookdir, config …)
      book_task.py
```

**Hướng phụ thuộc:**
- `app/api/app.py` gắn các router của `management.api` và `translate.api`.
- `management` và `translate` được dùng `app.config`, `app.db`, `app.errors`, `app.services.auth` (để kiểm tra quyền).
- Không gói nào import `app.api`.
- `app/__init__.py` để trống, tránh vòng import.

## Thư mục `data/`

```
data/
  management/                  (library/data hiện tại, chuyển nguyên)
    library.db (+ -wal, -shm)  database chung: sách, lĩnh vực, tài khoản, phiên đăng nhập
    covers/  backup/  history/  meta/
    summaries/  paths/  taxonomy.txt  taxonomy_map.txt     ← vẫn đưa lên git
  2025/
    Prompt Engineering for LLMs/
      book.toml
      trans/
        part/01.pdf            1 tách chương (EPUB: 01.xhtml, kèm trans/manifest.json)
        text/01.txt            2 trích text
        md/01.md               3 bản dịch thô
        docx/Prompt Engineering for LLMs_01.docx    4 tạo DOCX
        done/Prompt Engineering for LLMs_01.docx    bản đã duyệt (đầu vào của Slide)
        read/01.md (+ read/img/)   bản cho thẻ Đọc, tạo từ done/ hoặc docx/
      slide/
        md/01.md (+ md/img/)   sum/01.md   section/01.md
        pptx/Prompt Engineering for LLMs_01.pptx
      _old/                    chỉ có ở sách chuyển từ datas/: file cũ không xếp được chỗ
  unknown/
    <Tên sách>/ …
```

**Quy tắc đặt tên**
- **Năm:** số trong `(YYYY)` của tên file sách trong thư viện. Số này cũng là `books.year`. Không có năm thì vào `unknown/`.
- **Tên thư mục sách:** tên file (stem) trong thư viện, bỏ phần ` (YYYY)`. Ví dụ `Context Engineering (2026) MEAP` → `data/2026/Context Engineering MEAP/`.
- **Khoá chương** là `01`, `preface`, `appendix_a`… như hiện nay, bỏ dấu `_` ở đầu nếu có.
- **Tên file:**
  - file nội bộ (part, text, md, slide/md, sum, section) chỉ dùng khoá chương;
  - file hay được gửi đi (docx, done, pptx) giữ đủ tên sách để không lẫn khi chép ra ngoài.
- **`book.toml`** thay cho phần `pdf_splits` / `epub_splits` / `classification` của `env_split.py`:

```toml
# Do app ghi; sửa tay được.
title = "Prompt Engineering for LLMs"
stem = "Prompt Engineering for LLMs (2025)"        # cuốn trong thư viện
source = "BOOKS/Prompt Engineering for LLMs (2025).pdf"   # tính từ READBOOK
kind = "pdf"                                       # pdf | epub

[options]            # lần chạy gần nhất trên web, để điền sẵn
model = "claude"
columns = 1
ocr = false

[[chapters]]
key = "preface"
title = "Preface"
pages = [11, 14]     # PDF: trang đầu, trang cuối (từ 1, lấy cả hai đầu)

[[chapters]]
key = "01"
title = "Introduction to Prompt Engineering"
pages = [19, 31]
# EPUB: spine = 6  hoặc  spine = [7, 8]
```

Thứ tự `[[chapters]]` là thứ tự chương. Python chỉ có sẵn `tomllib` để đọc, nên ghi file bằng một hàm nhỏ tự viết; cấu trúc file cố định nên việc này đơn giản.

## Giai đoạn 1: chuyển code và dữ liệu, chưa đổi tính năng

**Điều kiện trước khi làm:** anh/chị đóng `KAHs_lib.bat`. Database đang mở (chế độ WAL) thì không được chuyển.

| Từ | Sang |
|---|---|
| `library/{__main__,cli,config,errors}.py`, `library/db/` | `src/code/app/` |
| `library/api/app.py`; route đăng nhập và job trong `library/api/routes.py` | `src/code/app/api/` |
| `library/services/{auth,jobs}.py`, `library/repositories/users.py` | `src/code/app/services/`, `src/code/app/repositories/` |
| Phần còn lại của `library/api/routes.py`, `schemas.py` | `src/code/management/api.py`, `schemas.py` |
| Các `library/services/*`, `library/repositories/*` còn lại | `src/code/management/` |
| `library/web/` | `src/code/app/web/` (component hiện tại vào `js/management/`) |
| `library/data/*` | `data/management/*` |
| `config/library.toml` | `config/app.toml`: thêm `books_dir`, `data_dir = "data"`; biến môi trường đổi tiền tố `LIBRARY_` → `READBOOK_` |
| `tests/lib/` | `tests/management/` (test đăng nhập, API chung, job runner sang `tests/app/`) |
| `tests/*.py` (translate, slide, utils) | `tests/translate/`, `tests/slide/`, `tests/utils/` |

**Việc kèm theo**
- **Lệnh:** `python -m library <lệnh>` → `python -m app <lệnh>`, giữ đủ các lệnh `serve`, `sync`, `summarize`, `paths`, `ingest`, `set-admin`, `retaxonomy`, `export-meta`, `import-meta`.
- **Import:**
  - bỏ việc tự thêm `src/code` vào `sys.path` trong `management` (`summary.py`, `paths.py`), vì `PYTHONPATH` đã có `src/code`;
  - pytest dùng `pythonpath = ["src/code"]`.
- **`.gitignore`:**
  - bỏ `/data/` và các dòng `library/data/...`;
  - thêm `/datas/`, `/data/*` và `!/data/management/`;
  - trong `data/management/` vẫn bỏ qua `library.db*`, `covers/`, `backup/`.
- **Kết quả:**
  - toàn bộ test pass (142 test của library + test của translate, slide, utils);
  - `KAHs_lib.bat` mở đúng thư viện với dữ liệu cũ;
  - kiểm tra trên trình duyệt: đăng nhập, Thư viện, Roadmap, Quản trị, một lần Quét lại.

## Giai đoạn 2: lõi dịch theo `data/<năm>/<Tên sách>/`

- **`translate/workspace.py`:**
  - quy tắc tên ở trên;
  - `bookFolder(stem)`;
  - `readBook(folder)` / `writeBook(folder, data)` cho `book.toml`;
  - `listBooks()` quét `data/*/*/book.toml`;
  - `chapterStatus(book)`: với mỗi chương, từng bước đã xong hay chưa, căn cứ file đầu ra có tồn tại không (giống `printTable` hiện nay). Thêm cột **Duyệt** = có file trong `done/`.
- **`utils/bookdir.py`:**
  - `Book` lấy chương từ `book.toml` và đường dẫn theo cấu trúc mới;
  - `openBook(input)` nhận một trong ba thứ: thư mục sách, file `book.toml`, hoặc file sách (trong `BOOKS/` hay ở đâu cũng được; thư mục được suy ra theo quy tắc tên).
  - Không đọc `classification` nữa.
- **`--init`:**
  - chưa có `book.toml`: tạo thư mục sách và `book.toml` với chương gợi ý (`suggest.py`), rồi in đường dẫn;
  - đã có: chỉ in gợi ý, không ghi đè.
- **Đi theo tự động:** `slide/pipeline.py` và `book_task.py` dùng chung `Book`, nên theo cấu trúc mới (`done/` thành `trans/done/`).
- **Log:** vẫn ghi vào `logs/` như cũ.
- **Lệnh terminal:**
  ```
  python src/code/translate/pipeline.py -i "BOOKS/Prompt Engineering for LLMs (2025).pdf" --init
  python src/code/translate/pipeline.py -i "data/2025/Prompt Engineering for LLMs" --step 34 -m claude
  ```
- **Test:** quy tắc tên (năm, `unknown`), đọc/ghi `book.toml`, `openBook` với 3 kiểu đầu vào, `chapterStatus`. Chạy thật bước 1–2 trên một PDF nhỏ (không tốn quota).

## Giai đoạn 3: trang Translate

### Chạy dịch từ web (T1)

- **Kiểu job mới: process.** Bộ chạy job trong `app/services/jobs.py` có thêm kiểu chạy một lệnh ngoài:
  - lệnh `[sys.executable, "src/code/translate/pipeline.py", "-i", <thư mục sách>, "--step", …, "--part", …, "-m", …, <tuỳ chọn>]`;
  - `cwd` = READBOOK, môi trường có `PYTHONIOENCODING=utf-8`;
  - mỗi dòng stdout/stderr thành một dòng log của job.
- **Kết quả theo mã thoát:**

  | Mã | Nghĩa | Giao diện |
  |---|---|---|
  | 0 | Xong | |
  | 1 | Có lỗi | |
  | 75 | Hết quota | hiện lệnh chạy lại và nút **Chạy lại** |
  | 130 | Đã dừng | |

- **Dừng:** tắt cả cây process (`taskkill /T /F /PID …` trên Windows) để `claude -p` / `codex` con cũng tắt. Chương đang dịch dở sẽ được dịch lại ở lần chạy sau.
- **Hàng đợi Translate:**
  - mỗi lượt là `{sách, bước, chương, model, tuỳ chọn}`, có `id`; các lượt chạy lần lượt, một process mỗi lúc, nên không bao giờ có hai process trên cùng một cuốn;
  - lượt kết thúc với mã 75 (hết quota) thì **cả hàng dừng** (trạng thái `paused`), các lượt sau giữ nguyên chờ **Chạy tiếp**. Lượt hết quota được chạy lại đầu tiên;
  - mã 1 (lỗi) thì ghi lại và chạy tiếp lượt sau;
  - bỏ được lượt đang chờ; Dừng chỉ tắt lượt đang chạy và dừng cả hàng;
  - hàng đợi chỉ nằm trong bộ nhớ: đóng server là mất các lượt đang chờ (phần đã dịch vẫn còn trên đĩa);
  - Management vẫn có bộ chạy job riêng như hiện nay, chạy song song với Translate.
- **Server tắt** (đóng cửa sổ `KAHs_lib.bat`) thì tắt luôn process dịch đang chạy.
- **Trạng thái chương** luôn đọc lại từ file, không lưu vào database. Chạy bằng terminal thì web cũng thấy ngay.

### API (`translate/api.py`)

Một cuốn được chỉ bằng hai phần đường dẫn `{year}/{title}` (tên thư mục năm và thư mục sách, mỗi phần mã hoá URL riêng). **Đợt này mọi route chỉ admin dùng.** Các route đọc bản dịch vẫn kiểm tra quyền qua một hàm duy nhất, `canRead(user, book, key)` (đợt này: chỉ admin), để Account sau này chỉ phải sửa hàm đó. Mọi đường dẫn file đều do server tự ghép từ thư mục sách, không bao giờ lấy nguyên từ trình duyệt.

| Method | Path | Ai dùng | Việc |
|---|---|---|---|
| GET | `/api/translate/books` | admin | danh sách sách dịch, số chương xong theo từng bước |
| POST | `/api/translate/books` | admin | `{stem, format}` → tạo thư mục và `book.toml` với chương gợi ý |
| GET | `/api/translate/books/{year}/{title}` | admin | thông tin sách và bảng trạng thái chương |
| GET | `/api/translate/books/{year}/{title}/suggest` | admin | gợi ý chia chương lại từ mục lục, không lưu |
| PUT | `/api/translate/books/{year}/{title}/chapters` | admin | lưu bảng chia chương vào `book.toml` |
| GET | `/api/translate/books/{year}/{title}/chapters/{key}` | admin (`canRead`) | `{md, source, original}`: bản đọc theo thứ tự `done` → `docx` → `md` (`source` cho biết là bản nào), và text gốc (`trans/text/<key>.txt`) |
| POST / DELETE | `/api/translate/books/{year}/{title}/chapters/{key}/review` | admin | đánh dấu đã duyệt: chép `docx/` → `done/` **chỉ khi `done/` chưa có file** (không bao giờ ghi đè bản đã sửa tay) / bỏ duyệt: chuyển file trong `done/` vào `_old/done/`, không xoá |
| GET | `/api/translate/books/{year}/{title}/img/{name}` | admin (`canRead`) | ảnh trong `trans/read/img/` của bản đọc |
| POST | `/api/translate/books/{year}/{title}/open` | admin | `{what: "docx" \| "folder", key}`: mở bằng Word / Explorer trên máy chạy thư viện. DOCX mở bản trong `done/` nếu có, không thì `docx/` |
| GET | `/api/translate/queue` | admin | trạng thái hàng (`idle` / `running` / `paused`), lượt đang chạy (log), các lượt chờ, vài lượt đã xong |
| POST | `/api/translate/queue` | admin | `{year, title, steps, keys, model, options}` → thêm lượt vào cuối hàng |
| DELETE | `/api/translate/queue/{run_id}` | admin | bỏ một lượt đang chờ |
| POST | `/api/translate/queue/stop` | admin | tắt lượt đang chạy, dừng cả hàng |
| POST | `/api/translate/queue/resume` | admin | chạy tiếp hàng đang dừng |

### Giao diện

```
[Management] [Translate] [Slide] [Pipeline] [Account]          ◐  admin  ⏻
```

- **Thanh trên cùng** chọn chức năng; app nhớ chức năng đang mở. Viewer chỉ thấy **Management** như hiện nay; 4 nút còn lại chỉ admin thấy.
  - **Slide**, **Pipeline**, **Account** hiện trang "Sắp có".
  - Trong **Management**, 3 trang Thư viện / Roadmap / Quản trị và ô tìm kiếm giữ nguyên, nằm dưới thanh này.
- **Translate, trang danh sách:**
  - mỗi cuốn một thẻ: bìa (lấy từ thư viện), tên, năm, 5 thanh tiến độ (Tách / Text / Dịch / DOCX / Duyệt, dạng `5/12`), lần chạy gần nhất;
  - có ô lọc theo tên;
  - nút **+ Dịch sách mới** (admin) mở hộp thoại: tìm sách trong thư viện → chọn PDF hay EPUB nếu cuốn có cả hai → xem bảng chương gợi ý → **Tạo**.
- **Translate, trang một cuốn:** hai thẻ **Đọc** và **Xử lý**.
  - **Đọc:**
    - cột trái là danh sách chương; chương chưa dịch bị mờ;
    - giữa là bản đọc dạng trang sách, có nhãn nguồn: **Đã duyệt** (`done`), **DOCX chưa duyệt** (`docx`) hoặc **Bản dịch thô** (`md`); nút **Trước / Sau**;
    - nút **Bản gốc** hiện text tiếng Anh song song bên phải;
    - nhớ chương đọc gần nhất của từng cuốn (localStorage).
  - **Xử lý** (chỉ admin):
    - bảng chương × bước (✓ / ·) có ô tick chọn chương;
    - khung chạy: chọn bước 1–4, model (mặc định `codex`), tuỳ chọn thêm (số cột, OCR, làm lại chương đã xong, limit, timeout), nút **Thêm vào hàng đợi**;
    - khung hàng đợi (cũng hiện ở trang danh sách): lượt đang chạy với log trực tiếp, các lượt chờ (nút bỏ), nút **Dừng** / **Chạy tiếp**;
    - **Chia chương:** bảng khoá / tên / từ trang / đến trang (EPUB là spine), nút **Gợi ý lại từ mục lục**, nút **Lưu**. Đổi khoảng trang của chương đã tách thì cảnh báo: phải chạy lại bước 1 với "làm lại";
    - mỗi chương có các nút **Mở DOCX** (Word), **Đã duyệt / Bỏ duyệt**, **Mở thư mục**.
- **Cửa sổ chi tiết sách trong Management** có thêm nút **Dịch cuốn này** (admin). Bấm vào thì tạo cuốn dịch nếu chưa có, rồi mở Translate. Nếu cuốn đã có bản dịch thì nút đổi thành **Mở bản dịch**.
- **Hiển thị markdown:**
  - dùng một thư viện markdown chép vào `web/vendor/` (app chạy được không cần internet);
  - **HTML thô trong file md bị escape**, vì nội dung do LLM viết, và sau này sinh viên cũng đọc.

## Giai đoạn 4: chuyển 18 cuốn từ `datas/`

- **Lệnh:** `python src/code/translate/migrate.py`.
  - Mặc định chỉ lập **danh sách đối chiếu** (HTML + TSV), giống lần đổi tên sách.
  - `--apply` mới chép file.
- **Đối chiếu:** tên cũ (`Prompt_Engineering_for_LLM`) được đoán ghép với cuốn trong thư viện (`Prompt Engineering for LLMs (2025)`). Anh/chị sửa file đối chiếu nếu đoán sai, rồi mới `--apply`.
- **Chép, không di chuyển:**
  - `part/`, `text/`, `tran/`, `docx/`, `done/`, `slide/`, `manifest.json` sang chỗ mới, đổi tên file theo quy tắc mới (`tran/X_01_vi.md` → `trans/md/01.md` …);
  - file và thư mục không nhận ra (PDF nằm ở gốc, `done2/`, `pdf_vi/`, `documents/`, `note_trans.md`, `*_vi.pdf`…) chép nguyên vào `<sách>/_old/`, giữ đường dẫn cũ bên trong.
- **`book.toml`:**
  - chương lấy từ `env_split.py` nếu cuốn có trong đó;
  - không có thì lấy theo các khoá tìm thấy trong tên file, không có khoảng trang. Bước 1 đã xong nên vẫn dịch tiếp được.
- **Cuốn chưa có trong thư viện** (`TryHackMe`…) được liệt kê riêng. Thêm sách vào `BOOKS/`, Quét lại, rồi chạy lại công cụ.
- **`datas/` không bị sửa.** Anh/chị tự xoá sau khi kiểm tra trên web.

## Sau đợt này: Account và module cho sinh viên

Thiết kế riêng, khi Translate đã ổn. Những điều anh/chị đã nói:
- Bảng `accounts` trong database quản lý `is_sv`, `is_learn` (đọc bản dịch), `is_lecture` (xem slide), và sách, chương được phép xem.
- `is_sv` do admin cấp sau khi tài khoản đăng ký.
- Sinh viên xem bài giảng và slide qua **một module web khác**: khi lên lớp, cả lớp vào chung một Wi-Fi, mỗi lớp dùng một tài khoản được giao.

Đợt này chỉ giữ một chỗ kiểm tra quyền duy nhất (`canRead`) để sau này nối vào.

## Tài liệu

`guide/` đã chia thành `management/`, `account/`, `trans/`, `slide/`, `pipeline/`, và `zother/` cho nội dung chung (tên file ghi rõ nội dung) (ngày 2026-11-14). Tài liệu mỗi chức năng nằm trong thư mục của nó.

- **Mới:** `guide/trans/translate.md`, hướng dẫn trang Translate (tạo cuốn dịch, chia chương, chạy, duyệt, đọc).
- **Cập nhật:**
  - `guide/trans/usage.md` (lệnh dịch với `data/<năm>`, bỏ `classification`), `guide/trans/config.md`, `guide/slide/slide.md` (đường dẫn `trans/done/`);
  - `README.md` (cấu trúc thư mục, lệnh chạy nhanh);
  - `guide/management/*` (`guide_lib.md`, `lib_start.md`, `lib_admin.md`, `lib_lan.md`, `lib_flow/*`): đường dẫn `library/` → `src/code/app|management`, `python -m app`, ảnh chụp lại vì có thanh chức năng mới;
  - `.claude/CLAUDE.md`.

## Để người làm tự quyết

- Thư viện markdown cụ thể, và cách escape HTML thô.
- Cách mã hoá `{id}`, chi tiết CSS và bố cục, miễn đúng các phần mô tả ở trên.
- Cách chia `routes.py` hiện tại giữa `app/api` và `management/api.py`, miễn đúng hướng phụ thuộc đã nêu.
- Tên hàm cụ thể. Code mới theo quy tắc camelCase của READBOOK.

## Thứ tự và điểm dừng

Mỗi giai đoạn xong thì báo anh/chị kiểm tra rồi mới sang giai đoạn sau:

1. Chuyển code và dữ liệu. Cần anh/chị đóng `KAHs_lib.bat` trước.
2. Lõi dịch theo thư mục mới.
3. Trang Translate.
4. Chuyển dữ liệu từ `datas/`. Anh/chị duyệt danh sách đối chiếu trước khi `--apply`.
