# Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Trang Pipeline chạy trọn một cuốn (dịch → duyệt hoặc không → slide → PDF) bằng một lượt `kind: "pipeline"` của hàng đợi chung.

**Architecture:** Gói mới `src/code/pipeline/`, gồm `command.py` (dựng và kiểm tra lệnh) và `run.py` (CLI gọi `translate.pipeline.main` rồi `slide.pipeline.main` trong cùng process). `app/services/runs.py` thêm kind `pipeline`. Web: `js/pipeline/`, gồm `status.js` (hàm thuần) và `index.js` (trang). Không thêm API: trang đọc tiến độ từ `/api/translate/books/…` và `/api/slide/books/…`.

**Tech Stack:** Python 3.12, FastAPI, pytest; vanilla JS, `node --test`.

**Spec:** `guide/pipeline/step/17_app_pipeline.md`

## Global Constraints

- Không commit. Tên hàm camelCase, tên biến snake_case, tối đa 15 ký tự (`READBOOK/.claude/CLAUDE.md`).
- Pipeline **không bao giờ** truyền `--overwrite` và không chép `docx/` sang `done/`.
- Mã thoát: 0 (xong hoặc chờ duyệt), 1 (lỗi, dừng), 75 (hết quota).
- Tuỳ chọn hợp lệ của lượt pipeline: `columns` (int 1–4), `ocr` (bool), `review` (`"skip"` | `"wait"`), `slide_model` (trong `MODELS`), `template` (trong `listTemplates()`), `pdf` (bool). `steps` phải là `"all"`.
- Không chạy AI thật khi kiểm tra: test giả `translate.pipeline.main` / `slide.pipeline.main`; trên trình duyệt thì chặn `POST /api/queue`.

## Review Focus

1. Hết quota ở giai đoạn slide rồi bấm Chạy tiếp: chạy lại đúng lệnh, bỏ qua phần đã xong, không gọi lại AI cho chương đã dịch. Test ở Task 1 (75 được truyền ra; lệnh chạy lại giống hệt).
2. "Chờ duyệt" khi chỉ một phần chương có `done/`: liệt kê đúng các chương còn thiếu, không làm slide cho chương nào. Test ở Task 1.
3. Chọn vài chương (`keys`): cả dịch lẫn slide chỉ chạy cho các chương đó. Test ở Task 1.
4. Dừng lượt pipeline đang xuất PDF: PowerPoint do bước 5 mở được dọn như lượt slide. Test ở Task 2 (`afterStop`).
5. Cuốn chọn từ thư viện chưa có thư mục dịch: trang tạo thư mục rồi hiện form; chọn lại cuốn đã có thì không tạo trùng. Kiểm trên trình duyệt ở Task 4.

---

### Task 1: `pipeline/command.py` và `pipeline/run.py`

**Files:**
- Create: `src/code/pipeline/__init__.py`, `src/code/pipeline/command.py`, `src/code/pipeline/run.py`
- Test: `tests/pipeline/__init__.py`, `tests/pipeline/test_command.py`, `tests/pipeline/test_run.py`

**Interfaces:**
- `command.buildCommand(folder: Path, keys: list[str], model: str, options: dict, python: str = sys.executable) -> list[str]`: cho ra `[python, <root>/src/code/pipeline/run.py, -i, folder, -m, model, (-p k1,k2), (-c N), (--ocr), --review R, --slide-model M, (-t T), (--no-pdf)]`. Sai thì `ConfigError`.
- `run.main(argv) -> int`, các cờ như trên.
  - Gọi `translate.pipeline.main(["-i", folder, "-s", "1234", "-m", model, (-p), (-c), (--ocr)])`.
  - Kiểm tra duyệt dựa trên `Book.donePath(k)`.
  - Gọi `slide.pipeline.main(["-i", folder, "-s", "12345" | "1234", "-m", slide_model, (-p), (-t)])`.

- [ ] **Step 1: Viết test hỏng.**
  - `test_command.py`:
    - `test_command_shape`: chạy bằng `writeBook` trên thư mục tạm; kiểm tra thứ tự cờ và không có `--overwrite`.
    - `test_command_rejects`: review lạ, `slide_model` lạ, template lạ, `columns` 5, tuỳ chọn lạ `overwrite`, khoá chương không có.
  - `test_run.py`: giả `run.translate_main` / `run.slide_main`, ghi lại argv, trả mã theo kịch bản:
    - `test_three_stages_in_order`;
    - `test_wait_stops_with_missing_chapters` (chương 01 có `done/`, 02 chưa: mã 0, in `[CHỜ DUYỆT]` có "02", slide không chạy);
    - `test_wait_all_reviewed_goes_on`;
    - `test_skip_goes_on_without_done`;
    - `test_quota_and_error_stop` (75 từ dịch thì trả 75 và slide không chạy; 1 từ slide thì trả 1);
    - `test_no_pdf_and_keys_passed`.
- [ ] **Step 2: Chạy** `pytest tests/pipeline`. Expected: FAIL (thiếu module).
- [ ] **Step 3: Viết code.**
  - `run.py` tham chiếu hai hàm chạy qua biến module `translate_main = translate.pipeline.main` và `slide_main = slide.pipeline.main`, để test thay được.
  - In dòng mở đầu mỗi giai đoạn. Bắt `ConfigError` thì in `[LỖI]` và trả 1.
- [ ] **Step 4: Chạy** `pytest tests/pipeline`. Expected: PASS.

### Task 2: Hàng đợi nhận kind `pipeline`

**Files:**
- Modify: `src/code/app/api/schemas.py` (`RunIn.kind` thêm `"pipeline"`), `src/code/app/services/runs.py` (`KINDS`, `laneOf`, `commandFor`, `afterStop`, `remember`), `src/code/app/web/js/queue.js` (tên lượt "Pipeline · <sách> · cả cuốn hoặc chương … · <model>")
- Test: `tests/app/test_queue_api.py`, `tests/web/queue.test.mjs`

- [ ] **Step 1: Viết test hỏng.**
  - `test_pipeline_run_queued_in_ai_lane_and_remembered`: build giả; kiểm tra làn `ai`, kind `pipeline`, `[options]` có `pipeline_review`, `pipeline_pdf`, `slide_template`, `model`.
  - `test_pipeline_run_rejects`: steps khác `"all"`, review lạ.
  - `test_after_stop_cleans_powerpoint_for_pipeline_with_pdf`: giả `pdf.killOwned`, ghi lại lời gọi.
  - Node: `runName({kind:"pipeline", title:"X", steps:"all", keys:[], model:"codex", options:{template:"base_red"}})` chứa "Pipeline · X · cả cuốn".
- [ ] **Step 2: Chạy.** Expected: FAIL.
- [ ] **Step 3: Viết code.**
  - `remember` cho kind pipeline gọi `translate_service.rememberOptions` (model và tuỳ chọn dịch) rồi `slide_service.rememberOptions` (slide model, template), sau đó ghi `pipeline_review`, `pipeline_pdf` bằng `writeOptions`.
  - `afterStop` áp dụng cho pipeline khi `options.pdf` khác false.
- [ ] **Step 4: Chạy** `pytest tests/app tests/pipeline` và `node --test tests/web/*.test.mjs`. Expected: PASS.

### Task 3: Trang Pipeline

**Files:**
- Create: `src/code/app/web/js/pipeline/status.js`, `src/code/app/web/js/pipeline/index.js`, `src/code/app/web/css/pipeline.css`, `tests/web/pipeline.test.mjs`
- Modify: `src/code/app/web/js/main.js`, `src/code/app/web/index.html`, `src/code/app/web/js/shell/soon.js`

**Interfaces (`status.js`, thuần):**
- `stageRows(tChapters, sChapters) -> [{key, title, cells: {part, text, md, docx, done, smd, sum, section, pptx, pdf}}]`: ghép theo khoá chương.
- `stageSummary(rows) -> string`: "Dịch 3/12 · Duyệt 0/12 · Slide 0/12 · PDF 0/12". Dịch tính theo `md`, Slide theo `pptx`.
- `waitingReview(rows, keys) -> string[]`: chương đã có DOCX mà chưa duyệt.
- `runFor(snap, year, title) -> run | null`: lượt (của bất kỳ kind nào) của cuốn này đang chờ hay đang chạy.
- `defaultsFrom(options, templates, fallbackTpl) -> {model, columns, ocr, review, slide_model, template, pdf}`.

- [ ] **Step 1: Viết test hỏng** `tests/web/pipeline.test.mjs` cho năm hàm trên, với số liệu cụ thể.
- [ ] **Step 2: Chạy.** Expected: FAIL (thiếu module).
- [ ] **Step 3: Viết code.**
  - `status.js` theo các hàm trên.
  - `index.js` theo bản phác của spec:
    - chọn sách từ `state.books`, tạo thư mục dịch bằng `tapi.create` khi chưa có;
    - form tuỳ chọn, gửi `addRun({kind: "pipeline", …})`;
    - bảng tiến độ, khung hàng đợi (`renderQueue`);
    - đọc lại 5 giây một lần khi `runFor` có lượt;
    - nút "Sửa ở Translate" và "Duyệt ở Translate" mở `openTranslateBook(year, title, "process")` rồi chuyển sang area translate.
  - `main.js`: area `pipeline` gọi `renderPipeline`.
- [ ] **Step 4: Chạy** `node --check` và `node --test tests/web/*.test.mjs`. Expected: PASS.

### Task 4: Trình duyệt, tài liệu, review

- [ ] **Step 1: Kiểm tra trên Edge headless,** server tạm cổng 8767 trên dữ liệu tạm.
  - Tìm "RAG", chọn cuốn có sẵn: form hiện giá trị mặc định, bảng tiến độ đúng (chương 01 có DOCX, slide, PDF).
  - Bấm Chạy cả cuốn: `POST /api/queue` bị chặn bằng `Fetch.enable`; kiểm tra thân yêu cầu (`kind` pipeline, `steps` all, `review` skip, `pdf` true, template).
  - Chọn "Chờ tôi duyệt": kiểm tra dòng "Chờ duyệt".
  - Chụp ảnh 1536 nền sáng và tối. Không có lỗi JS. Xoá profile.
- [ ] **Step 2: Viết tài liệu.** `guide/pipeline/pipeline.md` (hướng dẫn); spec 17 thêm "Đã làm"; `.claude/CLAUDE.md` thêm một dòng về `pipeline/`; memory.
- [ ] **Step 3: Chạy cả bộ test**, rồi review bằng reviewer mới.
