# Kế hoạch thực hiện: app nhiều chức năng và module Translate

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Dịch sách lấy thẳng từ thư viện vào `data/<năm>/<Tên sách>/`, quản lý và đọc bản dịch trên web (trang Translate). Code thư viện chuyển thành `src/code/app` + `src/code/management`.

**Architecture:**
- Lõi dịch giữ nguyên các bước 1–4, chỉ đổi chỗ lưu file (`utils/bookdir.py` đọc `book.toml` thay cho `env_split.py`).
- Web chạy đúng lệnh `translate/pipeline.py` trong process riêng, qua một hàng đợi.
- Trạng thái từng chương luôn đọc từ file trên đĩa.
- Server FastAPI chung (`app`) gắn router của `management` và `translate`.

**Tech Stack:** Python 3.12, FastAPI, SQLite, pymupdf, python-docx, vanilla JS (ES modules). Thư viện markdown JS chép sẵn vào `web/vendor/`.

**Spec:** `guide/trans/step/12_app_translate.md`.

## Global Constraints

- **Git:** không `git commit` (anh/chị tự commit). Thay bước "Commit" bằng bước chạy test.
- **`datas/`:** không sửa, không xoá bất kỳ file nào trong đó.
- **Server của anh/chị:**
  - không tắt `KAHs_lib.bat`. Phần B chỉ bắt đầu khi cổng 8765 trống, nếu chưa trống thì nhờ anh/chị đóng;
  - kiểm tra trên trình duyệt chạy server tạm ở cổng 8766, mật khẩu admin chỉ đưa qua biến môi trường `LIB_ADMIN_PASS`;
  - xoá profile Edge tạm sau mỗi lần chạy.
- **Thư viện ngoài:** không thêm gói pip mới. Thư viện markdown JS (`marked`, MIT, đúng một phiên bản) chép vào `src/code/app/web/vendor/`.
- **Quy ước code:**
  - code mới đặt tên camelCase (quy tắc READBOOK);
  - comment theo ngôn ngữ của file: `translate`, `utils`, `slide` viết tiếng Việt; `app`, `management` viết tiếng Anh;
  - giao diện tiếng Việt, giữ thuật ngữ kỹ thuật tiếng Anh.
- **Model:** mặc định `codex`. Lần chạy thử 3 cuốn (phần E) dùng `claude`.
- **Không đổi:** chỉ một `.gitignore` ở gốc; bảo vệ `by: ban` / `reviewed` của Management giữ nguyên.
- **Chạy test:** `.venv/Scripts/python -m pytest -o addopts="" -q` trong `READBOOK`. Mốc ban đầu: 142 test pass.

## Review Focus

1. **Tên sách có ký tự đặc biệt** (`#`, `&`, `'`, dấu chấm, chữ có dấu) đi qua URL và tên thư mục: tạo, mở, đọc đều được. Test ở C2.
2. **Đường dẫn lạ** trong `year`, `title`, `key`, tên ảnh (`..`, `a/b`, `%2e%2e`) bị từ chối (404/422), không bao giờ đọc ra ngoài thư mục sách. Test ở A2 và C2.
3. **File sách gốc bị đổi tên hay xoá** sau khi đã tạo cuốn dịch:
   - danh sách và chi tiết vẫn hiện (`source_ok = false`);
   - bước 2–4 vẫn chạy được;
   - bước 1 báo lỗi rõ.

   Test ở A3 và A5.
4. **Dừng lượt đang chạy** phải tắt cả process con (`claude -p`, `codex`). Test ở C1.
5. **Duyệt không bao giờ ghi đè** DOCX đã sửa tay trong `done/`. Test ở C2.

---

## Phần A: Lõi dịch theo `data/<năm>/<Tên sách>/` (không cần tắt server)

### Task A1: Chia lại `tests/` theo chức năng

**Files:**
- Move: `tests/test_{chunk,llm,runlog,steps,config}.py` → `tests/utils/`; `tests/test_{en2vi,ocr,suggest}.py` → `tests/translate/`; `tests/test_{docx2md,md2pptx,slidellm,slidemd}.py` → `tests/slide/`
- Create: `tests/utils/__init__.py`, `tests/translate/__init__.py`, `tests/slide/__init__.py` (rỗng)
- Modify: `pyproject.toml`: thêm `pythonpath = ["src/code", "."]` (`.` giữ `library` import được tới phần B)

- [ ] **Step 1:** Chuyển file, tạo `__init__.py`. Các dòng `import tests` trong file test vẫn chạy vì `tests/__init__.py` vẫn còn.
- [ ] **Step 2:** Chạy test. Expected: 142 passed.

### Task A2: `translate/workspace.py`: quy tắc tên và `book.toml`

**Files:**
- Create: `src/code/translate/workspace.py`
- Test: `tests/translate/test_workspace.py`

**Interfaces:**
- Produces:
  - `UNKNOWN = "unknown"`
  - `dataRoot() -> Path`: `getRoot() / "data"`
  - `splitStem(stem: str) -> tuple[str, str]`: trả về `(tên, năm)`; bỏ ` (YYYY)` ở bất kỳ đâu trong tên, gộp khoảng trắng thừa; không có năm thì năm là `UNKNOWN`
  - `bookFolder(stem: str, root: Path | None = None) -> Path`: `root/<năm>/<tên>`
  - `folderOf(year: str, title: str, root: Path | None = None) -> Path`:
    - `year` phải là 4 chữ số hoặc `UNKNOWN`;
    - `title` không được rỗng, không chứa `/ \ :`, không là `.` / `..`;
    - thư mục phải có `book.toml`;
    - sai thì `ConfigError`
  - `bookIdOf(folder: Path) -> tuple[str, str]`: trả về `(năm, tên)`
  - `@dataclass Chapter(key: str, title: str = "", pages: list[int] | None = None, spine: int | list[int] | None = None)`
  - `@dataclass BookCfg(title: str, stem: str, source: str, kind: str, options: dict, chapters: list[Chapter])`
  - `normKey(raw: str) -> str`: bỏ dấu `_` ở đầu, kiểm tra bằng `checkName`
  - `readBook(folder: Path) -> BookCfg`
  - `writeBook(folder: Path, cfg: BookCfg) -> Path`:
    - dòng đầu là comment `# Do app ghi; sửa tay được.`;
    - chuỗi viết bằng `json.dumps(s, ensure_ascii=False)` (hợp lệ trong TOML);
    - ghi bằng `utils.fileio.writeAtomic`
  - `listBooks(root: Path | None = None) -> list[Path]`: thư mục có `book.toml`, xếp năm giảm dần rồi theo tên; `unknown` xếp cuối

- [ ] **Step 1: Viết test (sẽ fail)**

```python
def test_split_stem():
    assert splitStem("Prompt Engineering for LLMs (2025)") == ("Prompt Engineering for LLMs", "2025")
    assert splitStem("Context Engineering (2026) MEAP") == ("Context Engineering MEAP", "2026")
    assert splitStem("No Year Book") == ("No Year Book", "unknown")

def test_toml_round_trip(tmp_path):
    cfg = BookCfg(title='C# & "Tips" \\ x', stem="C# & Tips (2024)", source="BOOKS/C# & Tips (2024).pdf", kind="pdf",
                  options={"model": "codex", "columns": 1, "ocr": False},
                  chapters=[Chapter("preface", "Preface", pages=[11, 14]), Chapter("01", "Intro", pages=[19, 31])])
    writeBook(tmp_path, cfg)
    assert readBook(tmp_path) == cfg
    assert (tmp_path / "book.toml").read_text(encoding="utf-8").startswith("# Do app ghi")

def test_epub_spine(tmp_path):  # spine = 6 và spine = [7, 8] đọc lại đúng kiểu
def test_folder_of_rejects(tmp_path):  # ("..","x"), ("2025","../x"), ("2025","a/b"), ("abcd","x"), thư mục không có book.toml → ConfigError
def test_norm_key():  # "_part1" → "part1"; "01" → "01"; "a/b" → ConfigError
def test_list_books_order(tmp_path):  # 2026/B, 2025/A, 2025/C, unknown/Z → [2026/B, 2025/A, 2025/C, unknown/Z]
```

- [ ] **Step 2:** Chạy `pytest tests/translate/test_workspace.py`. Expected: FAIL (`ModuleNotFoundError: translate.workspace`).
- [ ] **Step 3:** Viết `workspace.py` theo Interfaces.
- [ ] **Step 4:** Chạy lại. Expected: PASS.

### Task A3: `utils/bookdir.py` theo cấu trúc mới, bỏ `classification`

**Files:**
- Modify:
  - `src/code/utils/bookdir.py` (viết lại `Book` và `openBook`);
  - `src/code/utils/config.py`: xoá `findGroup`, `flatGroups`, `pickPlan`, `SplitCfg.groups`; `loadSplit` không bắt buộc `classification` nữa;
  - `src/code/translate/pipeline.py`: chạy bước 1 khi chưa có file sách thì `PipeError("Không tìm thấy file sách: …")`
- Test: `tests/utils/test_bookdir.py` (mới); `tests/utils/test_config.py` (bỏ test của các hàm đã xoá)

**Interfaces:**
- Consumes: `readBook`, `bookFolder`, `normKey` (A2)
- Produces:
  - `Book(name, kind, src, work, plan)`:
    - `name` = tên sách (không có năm);
    - `plan: dict[str, list[int] | int | None]` (`pages` cho PDF, `spine` cho EPUB);
    - `src` có thể là file không còn tồn tại
  - đường dẫn, với `T` là tên sách:

    | Hàm / thuộc tính | Đường dẫn |
    |---|---|
    | `partPath(k)` | `work/trans/part/<k>.pdf` (EPUB: `.xhtml`) |
    | `textPath(k)` | `work/trans/text/<k>.txt` |
    | `tranPath(k)` | `work/trans/md/<k>.md` |
    | `docxPath(k)` | `work/trans/docx/<T>_<k>.docx` |
    | `donePath(k)` | `work/trans/done/<T>_<k>.docx` |
    | `mani_path` | `work/trans/manifest.json` |
    | `mdPath(k)` | `work/slide/md/<k>.md` |
    | `sumPath(k)` | `work/slide/sum/<k>.md` |
    | `slidePath(k)` | `work/slide/section/<k>.md` |
    | `pptxPath(k)` | `work/slide/pptx/<T>_<k>.pptx` |

    Thuộc tính `*_dir` đi theo.
  - `openBook(src: Path, root: Path | None = None) -> Book`:
    - `src` là thư mục sách, file `book.toml`, hoặc file `.pdf` / `.epub`; file sách thì tra thư mục bằng `bookFolder(src.stem, root)`;
    - không có `book.toml` thì `ConfigError` (thông báo có chữ `--init`);
    - hai khoá chương trùng nhau sau `normKey` thì `ConfigError`

- [ ] **Step 1: Viết test (sẽ fail)**

```python
def test_paths_new_layout(tmp_path):   # mọi đường dẫn trong bảng trên, cho PDF; partPath của EPUB là .xhtml
def test_open_three_ways(tmp_path):    # thư mục, thư mục/book.toml, BOOKS/X (2024).pdf → cùng book.work
def test_open_without_toml(tmp_path):  # pytest.raises(ConfigError, match="--init")
def test_open_missing_source(tmp_path):  # source trỏ tới file không có → openBook vẫn chạy, book.src.name đúng
def test_dup_keys(tmp_path):           # chương "01" và "_01" → ConfigError
```

- [ ] **Step 2:** Chạy test. Expected: FAIL.
- [ ] **Step 3:** Viết lại `bookdir.py`; dọn `config.py`; thêm kiểm tra file sách ở `pipeline.py`.
- [ ] **Step 4:** Chạy toàn bộ test. Expected: PASS. Test cũ của slide / en2vi dùng đường dẫn kiểu cũ thì sửa theo bảng trên.

### Task A4: `--init` tạo thư mục sách và `book.toml`

**Files:**
- Modify:
  - `src/code/translate/suggest.py`: thêm `suggestChapters`; `suggest()` in gợi ý dạng `book.toml`, không còn nhắc `classification`;
  - `src/code/translate/workspace.py`: thêm `createBook`;
  - `src/code/translate/pipeline.py` (`--init`)
- Test: `tests/translate/test_suggest.py`, `tests/translate/test_workspace.py`

**Interfaces:**
- Produces:
  - `suggestChapters(src: Path, kind: str) -> list[Chapter]`:
    - PDF: lấy từ bookmark, chương cuối kết thúc ở trang cuối;
    - EPUB: mỗi mục có tên trong mục lục là một chương, `spine` là `int` hoặc `[đầu, cuối]`;
    - không có bookmark thì trả về `[]`
  - `createBook(src: Path, root: Path | None = None) -> Path`:
    - `source` ghi đường dẫn tương đối theo `getRoot()` nếu file nằm trong READBOOK, không thì đường dẫn tuyệt đối;
    - đã có `book.toml` thì `ConfigError("… đã có book.toml …")`
- **Hành vi `--init`:**
  - input là file và chưa có `book.toml`: tạo, in `Đã tạo <thư mục>\book.toml (N chương)` và bảng chương;
  - các trường hợp khác: chỉ in gợi ý, không ghi gì.

- [ ] **Step 1: Viết test (sẽ fail)**

```python
def test_suggest_chapters_pdf(tmp_path):  # PDF 6 trang, set_toc([[1,"Preface",1],[1,"Chapter 1. Intro",3],[1,"Chapter 2. More",5]])
    assert [(c.key, c.pages) for c in suggestChapters(pdf, "pdf")] == [("preface", [1, 2]), ("01", [3, 4]), ("02", [5, 6])]
def test_create_book(tmp_path, monkeypatch):  # monkeypatch utils.config.ROOT_DIR = tmp_path; BOOKS/X (2024).pdf
    folder = createBook(tmp_path / "BOOKS/X (2024).pdf")
    assert folder == tmp_path / "data/2024/X" and readBook(folder).source == "BOOKS/X (2024).pdf"
    with pytest.raises(ConfigError): createBook(tmp_path / "BOOKS/X (2024).pdf")
def test_init_command(tmp_path, monkeypatch):  # pipeline.main(["-i", str(pdf), "--init"]) == 0 và book.toml có 3 chương
```

- [ ] **Step 2:** Chạy test. Expected: FAIL.
- [ ] **Step 3:** Viết code theo Interfaces.
- [ ] **Step 4:** Chạy toàn bộ test. Expected: PASS.

### Task A5: Trạng thái chương; slide pipeline và `book_task` theo cấu trúc mới

**Files:**
- Create: `src/code/translate/status.py`
- Modify:
  - `src/code/book_task.py`: gọi lại pipeline bằng `-i str(book.work)`;
  - `src/code/slide/pipeline.py`, `src/code/utils/steps.py`: sửa chữ trợ giúp của `-i` thành "thư mục sách `data/<năm>/<tên>`, `book.toml`, hoặc file sách .pdf/.epub"; sửa docstring đang nhắc `data/ROOT`
- Test: `tests/translate/test_status.py`

**Interfaces:**
- Produces:
  - `STEPS = ("part", "text", "md", "docx", "done")`
  - `chapterStatus(book: Book) -> list[dict]`:
    - mỗi phần tử: `{key, title, pages, spine, steps: {part, text, md, docx, done: bool}, reader: "done" | "docx" | "md" | None}`;
    - `reader` là nguồn đọc theo thứ tự `done` → `docx` → `md`
  - `bookSummary(folder: Path) -> dict`: `{year, title, stem, kind, source_ok, chapters, counts: {bước: số chương}, updated}`. `updated` là mtime mới nhất của file trong `trans/`, hoặc `None`

- [ ] **Step 1: Viết test (sẽ fail)**

```python
def test_chapter_status(tmp_path):  # 2 chương; tạo part+text+md cho "01", thêm docx+done+slide/md cho "02"
    st = {c["key"]: c for c in chapterStatus(book)}
    assert st["01"]["steps"] == {"part": True, "text": True, "md": True, "docx": False, "done": False} and st["01"]["reader"] == "md"
    assert st["02"]["reader"] == "done"
def test_summary_source_missing(tmp_path):  # book.toml trỏ tới file không có → bookSummary(...)["source_ok"] is False, counts vẫn đúng
```

- [ ] **Step 2:** Chạy test. Expected: FAIL.
- [ ] **Step 3:** Viết code.
- [ ] **Step 4:** Chạy toàn bộ test. Expected: PASS.
- [ ] **Step 5: Kiểm tra thật, không tốn quota.** Một PDF nhỏ trong `BOOKS/` → `--init` → `--step 12` → thấy `data/<năm>/<tên>/trans/part` và `trans/text`. Sau đó xoá thư mục thử (đưa vào Recycle Bin).

### Task A6: Tài liệu phần dịch

**Files:** `guide/trans/usage.md`, `guide/trans/config.md`, `README.md` (sơ đồ thư mục, "Chạy nhanh")

- [ ] **Step 1:**
  - bỏ `data/ROOT` và `classification`;
  - viết cách dùng `--init` tạo `book.toml`, cú pháp `book.toml`, cây `data/<năm>/<tên>/trans|slide`;
  - `config.md` vẫn mô tả `env_split.py`, nhưng nói rõ file này chỉ còn dùng cho công cụ chuyển dữ liệu.
- [ ] **Step 2:** Chạy kiểm tra liên kết trong `guide/` (đoạn script đã dùng lúc chia thư mục). Expected: `all links ok`.

---

## Phần B: Chuyển code thư viện thành `app` + `management`

### Task B1: Chuyển gói Python và giao diện web

**Files:**
- Create: `src/code/app/`:
  - `__init__.py` (rỗng), `__main__.py`, `cli.py`, `config.py`, `errors.py`;
  - `db/` (`connection.py`, `schema.sql`, `migrate_002..009.sql`);
  - `api/__init__.py` (`create_app`), `api/app.py`;
  - `api/deps.py`: `get_settings`, `get_con`, `needUser`, `needAdmin`, `setCookie`, `COOKIE`;
  - `api/auth.py`: router `/api/auth/*`;
  - `api/schemas.py`: `Credentials`, `UserOut`;
  - `services/auth.py`, `services/jobs.py`, `services/opener.py`, `repositories/users.py`;
  - `web/`
- Create: `src/code/management/`:
  - `__init__.py`;
  - `api.py`: các route còn lại của `library/api/routes.py`;
  - `schemas.py`;
  - `tools.py`: `doSync`, `doIngest`, `doSummary`, `doPaths`, `HANDLERS`, `LABELS`, lấy từ `jobs.py`;
  - `services/`: mọi service còn lại;
  - `repositories/{books,custom_paths,fields,links}.py`
- Move: `library/web/` → `src/code/app/web/`. `js/components/*` → `js/management/*`, trừ `auth.js` → `js/shell/auth.js`. Sửa đường dẫn import trong `main.js`; component ở `js/management/` vẫn dùng `../store.js` như cũ.
- Move: `tests/lib/` → `tests/management/`, `conftest.py` → `tests/conftest.py`. `test_auth.py` và `test_config.py` → `tests/app/`.
- Delete: `library/*.py`, `library/api`, `library/db`, `library/services`, `library/repositories`, `library/web`. `library/data` để lại cho B2.

**Interfaces:**
- **`JobRunner(settings, handlers: dict, labels: dict)`:** giữ nguyên `start`, `stop`, `snapshot`. `app.state.tools` = `JobRunner` của Management. Các route `/api/admin/jobs*` đọc `request.app.state.tools`.
- **`app/config.py`:**
  - `ROOT_DIR = Path(__file__).resolve().parents[3]`;
  - file cấu hình `config/app.toml`;
  - biến môi trường `READBOOK_SETTINGS`, `READBOOK_SOURCES`, `READBOOK_LOGS`, `READBOOK_DATA`, `READBOOK_WEB`, `READBOOK_HOST`, `READBOOK_PORT`;
  - `Settings` thêm `translate_dir: Path` (mặc định `data`);
  - mặc định: `data_dir = "data/management"`, `logs_dir = "data/management/history"`, `web_dir = "src/code/app/web"`
- **Import:**
  - `management` import tuyệt đối `from app.config import …`, `from app.db import connect, transaction`, `from app.errors import …`;
  - không gói nào import `app.api` (trừ `app.api.app`);
  - bỏ việc tự thêm `SRC_CODE` vào `sys.path` trong `summary.py` / `paths.py`.

- [ ] **Step 1:** Chuyển file, sửa import bằng script (đổi `from ..config` → `from app.config` …). Chạy `python -c "import app.api, management.api"` với `PYTHONPATH=src/code`. Expected: không lỗi.
- [ ] **Step 2:** Sửa test: `library.` → `app.` / `management.`; `LIBRARY_` → `READBOOK_`; `PKG_DIR / "web"` → `WEB_DIR`. Bỏ `"."` khỏi `pythonpath` trong `pyproject.toml`.
- [ ] **Step 3:** Chạy toàn bộ test. Expected: PASS, cùng số test như sau phần A.

### Task B2: Dữ liệu, cấu hình, file khởi chạy

**Files:**
- Move: `library/data/*` → `data/management/`, gồm `library.db`, `-wal`, `-shm`. Sau đó xoá thư mục `library/` rỗng.
- Create: `config/app.toml`, từ `library.toml` với các khoá mới; xoá `library.toml`.
- Modify:
  - `KAHs_lib.bat`: sau khi có `.venv`, ghi `.venv\Lib\site-packages\readbook.pth` chứa `%~dp0src\code` nếu chưa có, rồi chạy `".venv\Scripts\python.exe" -m app serve`;
  - `.gitignore`: bỏ `/data/` và các dòng `library/data/...`; thêm `/datas/`, `/data/*`, `!/data/management/`, `/data/management/library.db`, `/data/management/library.db-*`, `/data/management/covers/`, `/data/management/backup/`

- [ ] **Step 1:** Kiểm tra cổng 8765 trống (`Get-NetTCPConnection -LocalPort 8765 -State Listen` không ra gì). Còn chạy thì dừng lại, nhờ anh/chị đóng `KAHs_lib.bat`.
- [ ] **Step 2:** Chuyển dữ liệu; viết `app.toml`, `.bat`, `.gitignore`; tạo `readbook.pth`.
- [ ] **Step 3:** Kiểm tra `git check-ignore`:
  - `data/management/summaries/x.md` → **không** bị bỏ qua;
  - `data/management/library.db` và `data/2025/X/book.toml` → bị bỏ qua.
- [ ] **Step 4:** Server tạm: `READBOOK_PORT=8766 .venv/Scripts/python -m app serve --no-browser`. Kiểm tra trên trình duyệt headless:
  - đăng nhập admin;
  - Thư viện hiện 281 cuốn;
  - Roadmap, Quản trị (3 thẻ), một lần Quét lại;
  - không có lỗi console.

  Tắt server tạm, xoá profile Edge.

### Task B3: Tài liệu Management theo đường dẫn mới

**Files:** `guide/management/**`, `.claude/CLAUDE.md`, `README.md`

- [ ] **Step 1:** Thay đường dẫn:

  | Cũ | Mới |
  |---|---|
  | `library/data/` | `data/management/` |
  | `library/web/` | `src/code/app/web/` |
  | `library/services/{auth,jobs,opener}` | `src/code/app/services/...` |
  | `library/services/*` còn lại | `src/code/management/services/*` |
  | `library/repositories/users` | `src/code/app/repositories/users` |
  | `library/repositories/*` còn lại | `src/code/management/repositories/*` |
  | `library/api/routes.py` | `src/code/management/api.py` + `src/code/app/api/{auth,deps}.py` |
  | `library/db/` | `src/code/app/db/` |
  | `python -m library` | `python -m app` |
  | `config/library.toml` | `config/app.toml` |
  | `LIBRARY_*` | `READBOOK_*` |

  Viết lại sơ đồ thư mục trong `lib_flow/01-kien-truc.md` và `README.md`.
- [ ] **Step 2:** Kiểm tra lại: `grep -rn "library/" guide/management README.md .claude/CLAUDE.md` chỉ còn chỗ nói về lịch sử. Kiểm tra liên kết: `all links ok`.
- [ ] **Step 3:** Báo anh/chị mở lại `KAHs_lib.bat` và nhấn Ctrl+Shift+R.

---

## Phần C: Trang Translate

### Task C1: Hàng đợi chạy lệnh dịch (`translate/queue.py`)

**Files:**
- Create: `src/code/translate/queue.py`
- Test: `tests/translate/test_queue.py`

**Interfaces:**
- **`buildCommand(folder: Path, steps: str, keys: list[str], model: str, options: dict, python: str = sys.executable) -> list[str]`**
  - lệnh: `[python, ROOT/src/code/translate/pipeline.py, "-i", str(folder), "-s", steps, "-m", model]`, thêm `-p a,b` khi có `keys`;
  - `options` hợp lệ: `columns` (int 1–4) → `-c`; `ocr` (bool) → `--ocr`; `overwrite` (bool) → `--overwrite`; `limit`, `timeout` (int > 0);
  - sai thì `InvalidInput`:
    - `steps` phải khác rỗng và chỉ gồm các số trong "1234";
    - `model` phải nằm trong `utils.llm.MODELS`;
    - `keys` phải thuộc `book.toml`.
- **`killTree(pid: int) -> None`:** Windows dùng `taskkill /T /F /PID`; nơi khác dùng `os.killpg`.
- **`class RunQueue(root: Path, build=buildCommand)`:**
  - `add(run: dict) -> dict`: `run = {year, title, steps, keys, model, options}`, gán `id`, gọi `build` để kiểm tra trước khi thêm;
  - `remove(run_id: int) -> dict`: chỉ lượt đang chờ;
  - `stop() -> dict`, `resume() -> dict`, `snapshot() -> dict`, `shutdown() -> None`;
  - `snapshot()` trả về `{state: "idle" | "running" | "paused", current: {run…, lines, elapsed, started} | None, waiting: [run…], done: [run… + {result, exit, elapsed}] (tối đa 10)}`.
- **Chạy:**
  - `Popen` với `cwd=root`, `stdout=PIPE`, `stderr=STDOUT`, `encoding="utf-8"`, `errors="replace"`;
  - `env` thêm `PYTHONIOENCODING=utf-8`, `PYTHONUNBUFFERED=1`;
  - trên Windows dùng `creationflags=CREATE_NEW_PROCESS_GROUP`;
  - log tối đa 500 dòng.
- **Kết quả:**

  | Tình huống | `result` | Hàng đợi |
  |---|---|---|
  | mã 0 | `done` | chạy lượt sau |
  | mã 1 | `failed` | chạy lượt sau |
  | mã 75 | `quota` | lượt quay về **đầu hàng**, `state = "paused"` |
  | `stop()` | `stopped` | lượt quay về đầu hàng, `state = "paused"` |

- [ ] **Step 1: Viết test (sẽ fail).** Dùng `build` giả trả về lệnh `python -c …`.

```python
def test_runs_and_logs_utf8():        # print('xin chào'); exit 0 → done, 'xin chào' nằm trong lines, state về idle
def test_quota_pauses_and_requeues():  # exit 75 → state paused, waiting[0] là chính lượt đó; resume() → chạy lại
def test_failure_continues():          # lượt 1 exit 1, lượt 2 exit 0 → done = [failed, done]
def test_stop_kills_child_tree():      # cha in pid của con (time.sleep(60)) rồi ngủ; stop() → trong 10 giây pid con không còn (tasklist /FI "PID eq n")
def test_remove_waiting():
def test_build_command_rejects():      # steps "5", model "gpt", key lạ → InvalidInput
```

- [ ] **Step 2:** Chạy test. Expected: FAIL.
- [ ] **Step 3:** Viết `queue.py`.
- [ ] **Step 4:** Chạy test. Expected: PASS.

### Task C2: Service và API của Translate

**Files:**
- Create: `src/code/translate/service.py`, `src/code/translate/api.py`, `src/code/translate/schemas.py`
- Modify: `src/code/slide/docx2md.py`: `docxMd(src, chap, allImages=False)` / `mdPart(src, out, chap, allImages=False)`. Khi `allImages=True`, hình không có chú thích vẫn được giữ (alt rỗng). Slide vẫn gọi như cũ.
- Modify: `src/code/app/api/app.py`:
  - gắn `translate.api.router`;
  - `app.state.translate_queue = RunQueue(ROOT_DIR)`;
  - khi server tắt (lifespan) gọi `shutdown()`
- Test: `tests/translate/test_api.py`

**Interfaces:**
- **`service.py`** (lỗi `ConfigError` đổi thành `InvalidInput` hoặc `NotFound`):
  - `listForWeb(settings) -> list[dict]`
  - `createFromLibrary(settings, stem: str, fmt: str) -> dict`: dùng file `settings.sources_dir / f"{stem}.{fmt}"`
  - `detail(settings, year, title) -> dict`: `{year, title, stem, kind, source_ok, options, chapters: chapterStatus}`
  - `suggestFor(settings, year, title) -> list[dict]`
  - `saveChapters(settings, year, title, chapters: list[dict]) -> dict`:
    - trả về `{detail, warnings: [key]}`; `warnings` là các chương đã có file `part` nhưng bị đổi khoảng hoặc bị bỏ khỏi bảng;
    - kiểm tra: khoá không trùng; `pages` là `[đầu, cuối]` với 1 ≤ đầu ≤ cuối; `spine` là `int` ≥ 1 hoặc `[a, b]`
  - `readChapter(settings, year, title, key) -> dict`:
    - trả về `{key, title, md, source: "done" | "docx" | "md" | None, original}`;
    - nguồn `done` / `docx`: tạo lại `trans/read/<key>.md` bằng `mdPart(src, out, key, allImages=True)` khi file đó chưa có hoặc cũ hơn DOCX nguồn
  - `imagePath(settings, year, title, name) -> Path`: `name` chỉ là tên file (không có `/`, `\`, `..`) và phải có trong `trans/read/img/`
  - `review(settings, year, title, key) -> dict`: chép `docx/` → `done/` **chỉ khi chưa có file trong `done/`**
  - `unreview(settings, year, title, key) -> dict`: chuyển file `done/…docx` vào `_old/done/`, tên có thêm dấu thời gian
  - `openPath(settings, year, title, what: "docx" | "folder", key: str | None) -> None`: DOCX mở bản `done/` nếu có, không thì `docx/`; dùng `app.services.opener`
  - `canRead(user, year, title, key) -> bool`: đợt này chỉ admin
- **`api.py`:** router với các route như bảng API trong spec, đường dẫn `/api/translate/books/{year}/{title}…` và `/api/translate/queue…`. Mọi route dùng `Depends(needAdmin)`.

- [ ] **Step 1: Viết test (sẽ fail).** Dùng `TestClient`, fixture `settings` có `translate_dir` tạm và `BOOKS` tạm chứa PDF có bookmark.

```python
def test_create_list_detail():        # POST {stem, format:"pdf"} → GET list có 1 cuốn → GET detail có 3 chương
def test_special_title_round_trip():  # stem "C# & Tips' v1.0 (2024)" → GET /api/translate/books/2024/{quote(title, safe='')} 200
def test_traversal_rejected():        # /books/2024/..%2F..%2Fx, /books/../x, img name "../book.toml" → 404 hoặc 422
def test_save_chapters_warns():       # có trans/part/01.pdf, đổi pages của "01" → warnings == ["01"]
def test_read_chapter_sources():      # chỉ trans/md/01.md → "md"; thêm docx có 1 hình → "docx" và có trans/read/img/01.1.jpg; review → "done"; done mới hơn → bản đọc tạo lại
def test_review_never_overwrites():   # done/T_01.docx có sẵn (nội dung riêng) → review → file giữ nguyên byte
def test_viewer_forbidden():          # tài khoản viewer → 403 cho list, chapter, queue
def test_queue_validation():          # POST queue với steps "5" → 422
```

- [ ] **Step 2:** Chạy test. Expected: FAIL.
- [ ] **Step 3:** Viết `service.py`, `schemas.py`, `api.py`; gắn vào `app`.
- [ ] **Step 4:** Chạy toàn bộ test. Expected: PASS.

### Task C3: Thanh chức năng (5 chức năng)

**Files:**
- Modify: `src/code/app/web/index.html`, `js/main.js`, `js/store.js` (`area` nhớ trong `REMEMBERED`), `css/app.css`
- Create: `js/shell/areas.js`

**Interfaces:**
- `state.area` ∈ `"management" | "translate" | "slide" | "pipeline" | "account"`; viewer luôn là `"management"`, không thấy thanh chức năng.
- `<main id="translate-page">` và `<main id="soon-page">` ("Sắp có" cho Slide / Pipeline / Account).
- Ô tìm kiếm, nút Quét lại, hàng danh mục, 3 nút Thư viện / Roadmap / Quản trị chỉ hiện ở `management`.

- [ ] **Step 1:** Viết code.
- [ ] **Step 2:** Kiểm tra trên trình duyệt headless (server tạm 8766):
  - admin chuyển qua đủ 5 chức năng;
  - viewer chỉ thấy Management;
  - tải lại trang vẫn đúng chức năng đã chọn.

### Task C4: Translate: danh sách, sách mới, hàng đợi

**Files:**
- Create: `js/translate/api.js`, `js/translate/list.js`, `js/translate/newBook.js`, `js/translate/queue.js`, `js/translate/index.js` (`renderTranslate(root)`)

**Interfaces:**
- `api.js`: một hàm cho mỗi route C2. Tên sách và năm mã hoá bằng `encodeURIComponent` từng phần.
- `queue.js`:
  - `renderQueue(el)`: hỏi `/api/translate/queue` 2 giây một lần khi `state` là `running`, 10 giây một lần khi `idle` / `paused`; ngừng hỏi khi rời trang;
  - nút **Dừng** / **Chạy tiếp** / bỏ lượt chờ;
  - khi `paused` vì quota, hiện câu "Hết quota. Bấm Chạy tiếp khi quota hồi."
- `list.js`: thẻ sách gồm:
  - bìa và tên, tra từ `state.books` theo `stem`;
  - năm, 5 thanh `x/y` (Tách / Text / Dịch / DOCX / Duyệt);
  - nhãn đỏ "Không thấy file sách" khi `source_ok` sai.
- `newBook.js`: hộp thoại:
  - tìm trong `state.books`, không cần dấu (`fold`);
  - chọn `pdf` / `epub` khi cuốn có cả hai;
  - **Tạo** → mở trang cuốn đó.

- [ ] **Step 1:** Viết code.
- [ ] **Step 2:** Kiểm tra trên trình duyệt headless:
  - tạo một cuốn từ hộp thoại;
  - thẻ hiện đúng số chương;
  - hàng đợi hiện `idle`.

  Xoá cuốn thử (Recycle Bin) và profile Edge.

### Task C5: Trang một cuốn: thẻ Xử lý

**Files:**
- Create: `js/translate/book.js` (`renderBook(root, year, title)`, thẻ Đọc / Xử lý), `js/translate/process.js`, `js/translate/chapterEditor.js`

**Interfaces:**
- **Bảng chương:** khoá, tên, trang/spine, 5 cột ✓/·, ô tick chọn chương.
- **Khung chạy:**
  - bước 1–4 (tick);
  - model: `<select>` các giá trị `MODELS`, mặc định `options.model` hoặc `codex`;
  - Tuỳ chọn thêm: số cột, OCR, Làm lại chương đã xong, limit, timeout;
  - nút **Thêm vào hàng đợi** → `POST /queue`.
- **Chia chương:**
  - bảng sửa được (thêm / xoá dòng);
  - nút **Gợi ý lại từ mục lục**;
  - nút **Lưu**; lưu xong có `warnings` thì hiện toast cảnh báo, nêu tên chương phải chạy lại bước 1 với "Làm lại".
- **Mỗi chương:**
  - **Mở DOCX** (khi có `docx` hoặc `done`);
  - **Đã duyệt** (khi có `docx`, chưa có `done`) / **Bỏ duyệt** (khi có `done`, có hỏi lại trước khi làm);
  - **Mở thư mục** (một nút cho cả cuốn).

- [ ] **Step 1:** Viết code.
- [ ] **Step 2:** Kiểm tra trên trình duyệt headless trên một cuốn thử:
  - sửa và lưu chia chương;
  - thêm lượt bước `12` → hàng đợi chạy xong → bảng chương đổi ✓;
  - không có lỗi console.

### Task C6: Thẻ Đọc

**Files:**
- Create: `js/translate/reader.js`, `src/code/app/web/vendor/marked.min.js` (một bản `marked` cố định, ghi phiên bản trong comment đầu file và trong `guide/trans/translate.md`)

**Interfaces:**
- `renderReader(el, book, key)`:
  - cột trái là danh sách chương; chương không có bản đọc bị mờ, không bấm được;
  - giữa là bản đọc;
  - nút **Bản gốc** bật / tắt cột text gốc (`white-space: pre-wrap`);
  - nút **Trước / Sau**;
  - nhớ chương gần nhất trong `storage` khoá `reader:<year>/<title>`.
- **Hiển thị markdown:** dùng `marked`, ghi đè `renderer.html` để **escape** HTML thô; link chỉ cho `http(s):`.
- **Ảnh:** `img/<name>` → `/api/translate/books/{year}/{title}/img/<name>`.
- Nhãn nguồn: **Đã duyệt** (`done`), **DOCX chưa duyệt** (`docx`), **Bản dịch thô** (`md`).

- [ ] **Step 1:** Viết code.
- [ ] **Step 2:** Kiểm tra trên trình duyệt headless:
  - một chương nguồn `md`, một chương `docx` và một chương `done` (có ảnh) đều hiện đúng, nhãn nguồn đúng;
  - một file md có `<script>alert(1)</script>` hiện thành chữ, không chạy.

### Task C7: Nút "Dịch cuốn này" trong Management, và tài liệu

**Files:**
- Modify: `js/management/detail.js` (admin)
- Create: `guide/trans/translate.md`
- Modify: `guide/management/lib_flow/capture-docs.mjs` (bấm thanh chức năng mới), `guide/management/guide_lib.md` (thanh chức năng)

**Interfaces:**
- `detail.js` hỏi danh sách cuốn dịch một lần (lưu cache, xoá cache khi tạo cuốn mới).
- `stem` đã có cuốn dịch → nút **Mở bản dịch**; chưa có → **Dịch cuốn này**: chọn định dạng nếu có cả hai, `POST`, rồi mở Translate.

- [ ] **Step 1:** Viết code và `translate.md` (tạo cuốn, chia chương, hàng đợi, quota, duyệt, đọc, CLI tương ứng).
- [ ] **Step 2:** Kiểm tra trên trình duyệt headless: nút đổi đúng giữa hai trạng thái. Chạy toàn bộ test và kiểm tra liên kết.

---

## Phần D: Chuyển dữ liệu dịch cũ từ `datas/`

### Task D1: `translate/migrate.py`

**Files:**
- Create: `src/code/translate/migrate.py`
- Test: `tests/translate/test_migrate.py`

**Interfaces:**
- `findOld(datas: Path) -> list[Path]`: thư mục (trừ `ROOT/`) có ít nhất một trong `part/ text/ tran/ docx/ done/ slide/`, hoặc có file `<tên thư mục>_*.pdf` ngay trong nó.
- `matchStem(name: str, stems: list[str]) -> tuple[str | None, float]`:
  - chuẩn hoá: chữ thường, `_` / `-` thành khoảng trắng, bỏ `(YYYY)`, bỏ ký tự không phải chữ / số;
  - so khớp bằng `difflib.SequenceMatcher`; điểm < 0.6 thì trả về `(None, điểm)`.
- `planMigration(datas: Path, books_dir: Path, split: SplitCfg | None, root: Path) -> list[dict]`:
  - mỗi dòng: `{old, name, stem, score, kind, target, keys, status}`;
  - `status` ∈ `ok`, `no_match`, `no_format`, `exists`, `dup`;
  - `kind` là `epub` nếu có `manifest.json` hoặc part `.xhtml`, không thì `pdf`.
- `writeReport(rows, tsv: Path, html: Path)` / `readReport(tsv: Path) -> list[dict]`: file mặc định `logs/migrate_datas.tsv` và `.html`. Anh/chị sửa cột `stem` rồi chạy `--apply`.
- `mapFile(rel: Path, name: str, title: str) -> Path | None`: đổi đường dẫn cũ (tính từ thư mục sách cũ) sang mới; `None` nghĩa là đưa vào `_old/`.

  | Cũ | Mới |
  |---|---|
  | `part/<N>_<k>.pdf\|.xhtml` | `trans/part/<k>.*` |
  | `text/<N>_<k>_text.txt` | `trans/text/<k>.txt` |
  | `tran/<N>_<k>_vi.md` | `trans/md/<k>.md` |
  | `docx/<N>_<k>.docx` | `trans/docx/<T>_<k>.docx` |
  | `done/<N>_<k>.docx` | `trans/done/<T>_<k>.docx` |
  | `manifest.json` | `trans/manifest.json` (ghi lại `source` cho file mới) |
  | `slide/md/<N>_<k>.md` | `slide/md/<k>.md` |
  | `slide/md/img/*` | giữ nguyên tên |
  | `slide/sum/<N>_<k>_sum.md` | `slide/sum/<k>.md` |
  | `slide/section/<N>_<k>_slide.md` | `slide/section/<k>.md` |
  | `slide/pptx/<N>_<k>.pptx` | `slide/pptx/<T>_<k>.pptx` |

- `applyMigration(rows, datas, books_dir, split, root) -> list[str]`:
  - chỉ xử lý dòng `ok`;
  - **chép** (`shutil.copy2`), không di chuyển;
  - `book.toml` lấy chương từ `split.pdf` / `split.epub` theo tên cũ nếu có, không thì từ các khoá tìm thấy trong tên file (không có khoảng trang);
  - đã có `book.toml` thì bỏ qua.
- Lệnh: `python src/code/translate/migrate.py` (lập danh sách) và `--apply [--report PATH]`.

- [ ] **Step 1: Viết test (sẽ fail).** Dựng `datas/` tạm: `LLM/RAG/Hands-On_RAG_for_Production/` có `tran/…_01_vi.md`, `part/…_01.xhtml`, `manifest.json`, `note.md`; `BOOKS/Hands-On RAG for Production (2026).epub`; `epub_splits` có `{"01": 5}`.

```python
def test_plan_matches():       # status ok, stem "Hands-On RAG for Production (2026)", kind "epub", target "2026/Hands-On RAG for Production"
def test_apply_copies():       # trans/md/01.md, trans/part/01.xhtml, _old/note.md có; book.toml có chương 01 spine 5
def test_datas_untouched():    # hash cả cây datas trước và sau apply bằng nhau
def test_apply_twice_skips():  # lần 2 → status exists, không ghi đè file đã có
def test_map_file():           # các dòng trong bảng mapFile, và "done2/x.docx" → None
```

- [ ] **Step 2:** Chạy test. Expected: FAIL.
- [ ] **Step 3:** Viết `migrate.py`.
- [ ] **Step 4:** Chạy toàn bộ test. Expected: PASS.

### Task D2: Chạy trên dữ liệu thật

- [ ] **Step 1:** Lập danh sách đối chiếu cho `datas/` thật. Mở `logs/migrate_datas.html` cho anh/chị duyệt; ghi rõ các dòng `no_match`, `dup` (ví dụ hai thư mục cũ cùng ứng với *Designing Large Language Model Applications*). **Dừng chờ anh/chị đồng ý.**
- [ ] **Step 2:** `--apply`. Kiểm tra trên trang Translate:
  - các cuốn chuyển sang hiện đúng số chương đã dịch;
  - *Hands-On RAG for Production* có 7 chương ở cột Dịch.

---

## Phần E: Chạy thử dịch hết 3 cuốn (model `claude`)

- [ ] **Step 1:** Tạo *Context Engineering for Multi-Agent Systems (2025)* (EPUB) và *RAG with Python Cookbook (2026)* (EPUB) trên trang Translate.
  - Xem bảng chương gợi ý, bỏ các mục không phải nội dung (Cover, Title Page, Copyright, Index, About the Author…).
  - Báo anh/chị danh sách chương trước khi chạy.
- [ ] **Step 2:** Xếp vào hàng đợi, cả ba lượt bước `1234`, model `claude`:
  - *Hands-On RAG for Production* (các chương còn lại, phần đã dịch tự được bỏ qua);
  - 2 cuốn mới.
- [ ] **Step 3:** Theo dõi:
  - hết quota thì báo anh/chị, chờ quota hồi rồi **Chạy tiếp**;
  - lỗi từng chương thì xem `logs/s3.log`, chạy lại riêng chương đó.
- [ ] **Step 4:** Xong:
  - kiểm tra mỗi cuốn đủ DOCX;
  - thẻ Đọc hiện được mọi chương (nguồn `docx`);
  - báo kết quả (số chương, thời gian, lỗi nếu có).

  Duyệt DOCX (`done/`) là việc của anh/chị.

## Thứ tự và điểm dừng

**A → B → C → D → E.**
- Sau mỗi phần: báo anh/chị kết quả và số test pass.
- B cần anh/chị đóng `KAHs_lib.bat`.
- D2 cần anh/chị duyệt danh sách.
- E tốn quota `claude` nhiều giờ (anh/chị đã đồng ý dịch hết 3 cuốn).
