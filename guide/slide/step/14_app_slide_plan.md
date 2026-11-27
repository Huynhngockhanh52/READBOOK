# Slide (Lecture) on the web — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Turn the "Slide" area into a real page: run the slide pipeline (now 5 steps, step 5 = PPTX → PDF through the
local PowerPoint) from a shared two-lane queue, see each chapter's state in a table, and view a chapter's PDF beside its
slide list (title + speaker notes) with PPTX/PDF downloads.

**Architecture:** Python: `slide/pdf.py` (step 5, PowerShell + PowerPoint COM), `slide/deck.py` (read PPTX: slide list,
template tag), `slide/service.py` + `slide/api.py` (`/api/slide`), a shared `RunQueue` with lanes in
`app/services/runqueue.py`, dispatch in `app/services/runs.py`, router `app/api/queue.py` (`/api/queue`).
Web: shared `js/queue.js`, `js/slide/*.js`, `css/slide.css`.

**Tech Stack:** Python 3.12 (`.venv`), FastAPI, python-pptx, stdlib `subprocess`/`winreg`/`zipfile`; PowerShell 5.1 +
PowerPoint COM; vanilla JS ES modules; Node test runner for pure JS.

**Spec:** `guide/slide/step/14_app_slide.md`

## Global Constraints

- No git commits (user rule). No new Python dependencies (no pywin32, no LibreOffice).
- Never touch or kill a PowerPoint the user opened: step 5 refuses to start a chapter while any `POWERPNT.EXE` runs
  ("PowerPoint đang mở — đóng PowerPoint rồi xuất PDF lại"); only the PID step 5 started may be killed (timeout 120 s
  per chapter, or Stop).
- No PowerPoint installed → "Máy chạy server chưa có PowerPoint"; other steps unaffected.
- Output names: `slide/pdf/<T>_<k>.pdf`; backups `slide/_old/<dir>/<name>.<YYYYmmdd-HHMMSS>.<ext>` (dir = sum |
  section | pptx); template tag `core_properties.category = "template:<name>"`; book choice `[options] slide_template`
  (and `slide_model`); saving options merges into `[options]` (Translate too).
- CLI default steps `12345`. Step 5 skips a PDF newer than its PPTX, redoes an older one; `--overwrite` redoes all.
- Queue: `/api/queue` (GET, POST, DELETE `/{id}`, POST `/stop`, `/resume`); runs carry `kind` translate | slide; lane
  "ai" = runs with an AI step (translate 3; slide 2, 3), lane "quick" = the rest; quota (75) pauses only lane ai; two
  runs on the same book never run at once. `/api/translate/queue` is removed.
- `/api/slide` and `/api/queue` are admin-only. Every path is built by the server from the book folder.
- UI copy in Vietnamese, sentence case; docs in Vietnamese prose with English tech terms.
- Test command: `.venv/Scripts/python -m pytest -o addopts="" -q -p no:cacheprovider` (Node tests run through
  `tests/translate/test_markdown_js.py`).
- Checks never touch real `data/` books, `datas/`, or the user's server on 8765; headless Edge profiles are deleted
  after each run; the admin password is never written anywhere.

## Review Focus

1. The user opens PowerPoint while step 5 converts (PowerPoint is single-instance, their file opens inside our
   instance) → our script must not Quit it, and Python must not kill it after a normal finish. Pinned by
   `test_script_never_quits_a_powerpoint_in_use` and `test_normal_finish_never_kills` (Task 2).
2. A stale pid file from a crashed run, then Stop on a later run → must not kill a PowerPoint the user opened since.
   Pinned by `test_kill_owned_ignores_old_pid_file` (Task 2).
3. Titles with special characters (`C# & Tips' v1.0`) in slide URLs and download names. Pinned by
   `test_special_title_download` (Task 6).
4. A PPTX re-saved by hand in PowerPoint (title placeholder gone, category lost) → slide list falls back to the first
   text, template unknown, no crash. Pinned by `test_slide_list_without_title_placeholder` (Task 3).
5. The same book queued in both lanes → the quick run waits for the AI run on that book. Pinned by
   `test_same_book_never_runs_twice` (Task 5).

---

### Task 1: Five-step plumbing

**Files:**
- Modify: `src/code/utils/steps.py` (`addArgs`, `parseSteps`), `src/code/utils/runlog.py` (`eachPart`),
  `src/code/utils/bookdir.py` (`Book.pdfPath`, docstring)
- Test: `tests/utils/test_steps.py`, `tests/utils/test_runlog.py`, `tests/utils/test_bookdir.py`

**Interfaces:**
- Produces: `parseSteps(raw: str, last: int = 4) -> list[int]`; `addArgs(ap, model_help, steps: str = "1234")`;
  `eachPart(..., stale: Callable[[Path, Path], bool] | None = None)` — an existing output is redone when
  `stale(src, out)` is true; `Book.pdfPath(key) -> slide_dir / "pdf" / f"{stem(key)}.pdf"`.

- [ ] **Step 1: Failing tests**
  - `testParseFive`: `parseSteps("54321", last=5) == [1, 2, 3, 4, 5]`; `parseSteps("5")` raises `PipeError` with "1-4".
  - `test_each_part_redoes_stale`: out older than src + `stale=isNewer` → work called, log DONE; out newer → skipped;
    `stale=None` with out older → skipped.
  - `test_pdf_path`: `Book("Bk", …).pdfPath("_part1") == work/"slide"/"pdf"/"Bk_part1.pdf"`.
- [ ] **Step 2: Run** `pytest tests/utils -q` — Expected: the 3 new tests FAIL.
- [ ] **Step 3: Implement** the three signatures above (message `--step chỉ gồm các số 1-{last}`).
- [ ] **Step 4: Run** `pytest tests/utils tests/slide tests/translate -q` — Expected: PASS.

### Task 2: Step 5 — PPTX → PDF through PowerPoint

**Files:**
- Create: `src/code/slide/pdf.py`, `src/code/slide/pptx2pdf.ps1`, `tests/slide/test_pdf.py`, `tests/slide/test_pipeline.py`
- Modify: `src/code/slide/pipeline.py`

**Interfaces:**
- Consumes: Task 1 (`eachPart(stale=)`, `parseSteps(last=)`, `addArgs(steps=)`, `Book.pdfPath`).
- Produces (`slide/pdf.py`):
  - `BUSY`, `NO_PPT` (copy from Global Constraints), `TIMEOUT = 120`, `PID_NAME = ".powerpoint.pid"`, `class PdfError(RuntimeError)`
  - `findPowerPoint() -> Path | None` (winreg `App Paths\POWERPNT.EXE` in HKLM then HKCU; None off Windows)
  - `running() -> list[int]` (PIDs of `POWERPNT.EXE` via `tasklist /FI "IMAGENAME eq POWERPNT.EXE" /FO CSV /NH`)
  - `killPid(pid: int) -> None` (`taskkill /F /PID`, only when `pid in running()`)
  - `psCommand(src: Path, tmp: Path, pid_file: Path) -> list[str]` (`powershell.exe -NoProfile -NonInteractive
    -ExecutionPolicy Bypass -File pptx2pdf.ps1 -Src … -Out … -PidFile …`)
  - `convert(src: Path, out: Path, timeout: int = TIMEOUT) -> str`
  - `killOwned(pid_file: Path, since: float = 0.0) -> bool`
  - `pdfBook(book: Book, keys: list[str], overwrite: bool, log: RunLog) -> list[str]`
- `pptx2pdf.ps1` contract: params `-Src -Out -PidFile`; right after `New-Object -ComObject PowerPoint.Application`
  writes the (only) `POWERPNT` PID to `-PidFile`; `Presentations.Open(Src, ReadOnly, Untitled=false, WithWindow=false)`;
  `SaveAs(Out, 32)`; `Close()`; `Quit()` only if `Presentations.Count -eq 0`; exit 1 + message on stderr on error.
- `convert` algorithm: `running()` non-empty → `PdfError(BUSY)` before anything runs; tmp = `<stem>.tmp.pdf` beside
  `out`; run `psCommand` with timeout; timeout → `killOwned(pid_file)` and `PdfError("PowerPoint không xong sau {t} giây")`;
  non-zero exit → `PdfError(<last non-empty output line>)`; then `os.replace(tmp, out)`. `finally`: delete tmp; after a
  normal finish wait up to 15 s for our PID to exit but **never kill it** (the user may have opened a file in it);
  delete the pid file. Returns `"xong | <size>"`.
- `pdfBook`: `eachPart(log, keys, k -> (pptxPath, pdfPath), work, overwrite, "chưa có PowerPoint (bước 4)", "xuất",
  stale=isNewer)`; `work` raises `PdfError(NO_PPT)` when `findPowerPoint()` is None (lazy: fresh books never error);
  deletes a leftover pid file before the first chapter.
- Pipeline: `STEP_NAMES[5] = "PDF"`, `NEEDS[5] = "PowerPoint (pptx)"`, chain gets `book.pdfPath`,
  `addArgs(..., steps="12345")`, `parseSteps(args.step, 5)`, step 5 → `pdf.pdfBook`; docstring lists 5 steps.

- [ ] **Step 1: Failing tests** (`tests/slide/test_pdf.py`; fakes replace `pdf.psCommand` with a `python -c` script
  that writes the tmp path and the pid file, `pdf.running`, `pdf.findPowerPoint`, `pdf.killPid`):
  - `test_convert_writes_tmp_then_renames`: out has the fake bytes; no `*.tmp.pdf`, no pid file left.
  - `test_busy_powerpoint_is_not_touched`: `running → [4242]` → `PdfError` with "PowerPoint đang mở"; fake never ran;
    `killPid` never called.
  - `test_timeout_kills_only_own_pid`: fake writes pid 777 then sleeps 30; `timeout=1` → killed == [777]; "giây" in error.
  - `test_normal_finish_never_kills`: fake writes pid 778, exits 0, `running` keeps returning [778] → killed == [].
  - `test_failure_message`: fake prints "Không mở được file" and exits 1 → message in error; out absent.
  - `test_pdf_book_skips_fresh_redoes_stale`: fresh PDF → fake not called; touch PPTX newer → redone.
  - `test_no_powerpoint`: `findPowerPoint → None`: chapter needing work fails with "chưa có PowerPoint"; all-fresh → [].
  - `test_kill_owned_ignores_old_pid_file`: pid file mtime < since → False, no kill; newer → True, killed.
  - `test_script_never_quits_a_powerpoint_in_use`: `pptx2pdf.ps1` text contains `Presentations.Count -eq 0` before `Quit()`.
  - `test_real_powerpoint_export` (skip unless `READBOOK_REAL_PPT=1`, PowerPoint found and not running): 2-slide deck
    → PDF starting `%PDF`, 2 pages (pymupdf).
  - `tests/slide/test_pipeline.py::test_step5_through_main` (ROOT_DIR → tmp, `pdf.convert` faked): `main(["-i", folder,
    "-s", "5"]) == 0` and the PDF exists; `main([... "-s", "6"]) == 1`.
- [ ] **Step 2: Run** `pytest tests/slide/test_pdf.py tests/slide/test_pipeline.py -q` — Expected: FAIL (no module).
- [ ] **Step 3: Implement** `pdf.py`, `pptx2pdf.ps1`, pipeline changes.
- [ ] **Step 4: Run** the same — Expected: PASS (real test skipped). Then once:
  `READBOOK_REAL_PPT=1 pytest tests/slide/test_pdf.py -k real` — Expected: PASS on this machine.

### Task 3: Keep hand edits, tag the template, read decks

**Files:**
- Create: `src/code/slide/deck.py`, `tests/slide/test_deck.py`
- Modify: `src/code/slide/pipeline.py` (`keepOld`), `src/code/slide/md2pptx.py` (`makePptx`), `tests/slide/test_md2pptx.py`,
  `tests/slide/test_pipeline.py`

**Interfaces:**
- Produces:
  - `keepOld(book: Book, paths: list[Path]) -> list[Path]` (pipeline): copies each existing file to
    `slide/_old/<parent dir>/<stem>.<YYYYmmdd-HHMMSS><suffix>` (`-2`, `-3` if taken); called by `doStep` for steps
    2–4 when `--overwrite`, for chapters whose input exists; logs "Đã chép N bản cũ vào slide/_old/".
  - `makePptx` sets `prs.core_properties.category = f"template:{tpl.name}"`.
  - `deck.templateOf(pptx: Path) -> str | None` (zip `docProps/core.xml`, no python-pptx load),
    `deck.slideCount(pptx: Path) -> int` (count `ppt/slides/slide<n>.xml`; 0 if unreadable),
    `deck.slideList(pptx: Path) -> list[dict]` → `[{"n": 1, "title": str, "notes": str}]`; title = title placeholder
    text, else the first non-empty text of the slide, else ""; broken file → `ConfigError("Không đọc được <name>: …")`.

- [ ] **Step 1: Failing tests**
  - `test_keep_old_copies_before_overwrite`: `slide/section/01.md` copied to `slide/_old/section/01.<stamp>.md`
    (regex `01\.\d{8}-\d{6}\.md`), original unchanged; missing paths ignored; two calls in the same second → 2 files.
  - `testTemplateTag` (test_md2pptx): `Presentation(out).core_properties.category == "template:base_red"`.
  - `test_slide_list` / `test_slide_list_without_title_placeholder`: deck with a Title slide ("Mở đầu", notes "Lời giảng
    1") and a blank-layout slide holding a textbox "Chỉ có chữ" → `[{"n":1,"title":"Mở đầu","notes":"Lời giảng 1"},
    {"n":2,"title":"Chỉ có chữ","notes":""}]`; `templateOf` None, then "base_red" after setting category; `slideCount == 2`;
    garbage file → `slideCount == 0`, `templateOf is None`, `slideList` raises `ConfigError`.
- [ ] **Step 2: Run** `pytest tests/slide -q` — Expected: new tests FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** `pytest tests/slide -q` — Expected: PASS.

### Task 4: Slide service (+ Translate options merge)

**Files:**
- Create: `src/code/slide/service.py`, `tests/slide/test_service.py`
- Modify: `src/code/translate/service.py` (`rememberOptions` merges), `tests/translate/test_service.py`

**Interfaces:**
- Consumes: `translate.service.openFolder/Missing`, `translate.workspace` (`listBooks`, `readBook`, `writeBook`,
  `folderOf`, `bookIdOf`), Task 2 `PID_NAME`, Task 3 `deck.*`.
- Produces (`slide/service.py`):
  - `STEPS = ("done", "md", "sum", "section", "pptx", "pdf")`, `DEFAULT_TEMPLATE = "base_red"`
  - `listTemplates() -> list[str]` (names with both `.pptx` and `.yaml` in `TPL_DIR`, sorted)
  - `chapterRows(book, cfg) -> list[dict]`: `{key, title, steps: {STEPS: bool}, pdf_stale: bool, template: str | None,
    slides: int | None, updated: float | None}` (`updated` = PDF mtime)
  - `listForWeb(settings) -> list[dict]`: `{year, title, stem, chapters, counts: {STEPS: int}, updated}`, or
    `{year, title, error}`
  - `detail(settings, year, title) -> dict`: `{year, title, stem, template, templates, model, chapters}`; template =
    `options.slide_template` if still listed, else `DEFAULT_TEMPLATE`; model = `slide_model` or `model` or "codex"
  - `slides(settings, year, title, key) -> {key, title, template, count, updated, slides}` (Missing without PPTX)
  - `pdfFile(...)`, `pptxFile(...) -> Path` (Missing when absent)
  - `openPath(settings, year, title, what: "folder"|"section"|"pptx", key, opener) -> Path` (folder = `slide/`, made if absent)
  - `buildCommand(folder, steps, keys, model, options, python=sys.executable) -> list[str]`: steps ⊂ "12345", model in
    `MODELS`, keys in book.toml, options ⊂ {template, overwrite, limit, timeout}; template in `listTemplates()`;
    → `[py, ROOT/src/code/slide/pipeline.py, -i, folder, -s, <sorted steps>, -m, model, (-p k1,k2), (-t tpl),
    (--overwrite), (--limit n), (--timeout n)]`
  - `commandFor(settings, run) -> list[str]`, `pidFile(settings, run) -> Path`,
    `rememberOptions(settings, year, title, model, template: str | None) -> None` (merge `slide_model`, `slide_template`)
- `translate.service.rememberOptions` writes `{**cfg.options, "model": model, **options}`.

- [ ] **Step 1: Failing tests** (`tests/slide/test_service.py`, book `2024/X` with chapters 01, 02; 01 has done DOCX,
  PPTX tagged base_red, PDF):
  - `test_detail_rows`: 01 steps done/pptx/pdf True, `pdf_stale` False, template "base_red", slides 1; 02 all False;
    after making the PPTX newer → `pdf_stale` True; `templates` ⊇ {"base_red", "base_blue"}.
  - `test_list_counts`: counts done 1, pptx 1, pdf 1, md 0.
  - `test_missing_files`: `slides/pdfFile/pptxFile` for 02 raise `Missing`.
  - `test_build_command`: exact list for `("53", ["02"], "claude", {"template": "base_blue", "overwrite": True,
    "timeout": 60})`; ConfigError for steps "6" / "", model "gpt", key "99", option "rm", template "nope", limit 0.
  - `test_remember_options_merge`: slide remember keeps translate's `model`/`columns`; translate remember keeps
    `slide_template` (in `tests/translate/test_service.py`).
- [ ] **Step 2: Run** `pytest tests/slide/test_service.py tests/translate/test_service.py -q` — Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** same — Expected: PASS.

### Task 5: Shared queue with two lanes

**Files:**
- Create: `src/code/app/services/runqueue.py`, `src/code/app/services/runs.py`, `tests/app/test_runqueue.py`
- Move: `src/code/translate/runqueue.py` → `src/code/translate/command.py` (keeps `buildCommand`, `isInt`);
  `tests/translate/test_queue.py` → `tests/translate/test_command.py` (only `test_build_command`)
- Modify: `src/code/translate/service.py` (import)

**Interfaces:**
- Produces:
  - `RunQueue(cwd: Path, build: Callable[[dict], list[str]], laneOf: Callable[[dict], str] = lambda r: "ai",
    onStop: Callable[[dict], None] | None = None)`; `LANES = ("ai", "quick")`;
    `RUN_FIELDS = ("kind", "year", "title", "steps", "keys", "model", "options")`; `MAX_DONE = 12`.
  - `add(run) -> snapshot` (validates through `build`, item gets `id`, `added`, `lane`); `remove(id)`;
    `stop(lane)`, `resume(lane)` (ConfigError for an unknown lane / nothing to stop / not paused); `shutdown()`;
    `snapshot() -> {"lanes": {"ai": {"state", "current", "waiting"}, "quick": {...}}, "done": [...]}`.
  - Scheduling: each lane has its own worker, runs one at a time; it takes the first waiting run whose
    `(year, title)` is not the other lane's current run; if none can start it waits on a `threading.Condition`
    (woken when a run ends, is added, or the queue resumes). Exit 75 → that run back to the head of its lane,
    that lane paused. `stop(lane)` kills the tree, then calls `onStop(cur)`; `cur` carries `_wall` (= `time.time()`
    at start). `shutdown()` does the same for both lanes.
  - `runs.laneOf(run) -> "ai" | "quick"` (AI steps: translate "3", slide "23"); `runs.commandFor(settings, run)`
    (dispatch on `kind`; else `ConfigError("Loại lượt chạy không hợp lệ")`); `runs.afterStop(settings, run)` (slide
    run with step 5 → `pdf.killOwned(slide_service.pidFile(settings, run), since=run["_wall"])`);
    `runs.remember(settings, run)` (per-kind `rememberOptions`).

- [ ] **Step 1: Failing tests** (`tests/app/test_runqueue.py`: the old queue tests adapted to `snap["lanes"]["ai"]`,
  plus):
  - `test_quick_lane_runs_beside_a_long_ai_run`: AI run (book A, sleeps 5) and quick run (book B) → B done while A
    is still current.
  - `test_same_book_never_runs_twice`: AI run on X (sleeps 2), quick run on X → B not started while A runs; done order
    `[B, A]`.
  - `test_quota_pauses_only_ai_lane`: AI exit 75 + quick run → ai "paused", quick finishes, quick "idle".
  - `test_stop_calls_on_stop`: `onStop` receives the run with `_wall`.
  - `test_lane_of` and `test_command_for_unknown_kind` (in the same file, against `runs`).
- [ ] **Step 2: Run** `pytest tests/app/test_runqueue.py -q` — Expected: FAIL (no module).
- [ ] **Step 3: Implement**, move files, fix imports.
- [ ] **Step 4: Run** `pytest tests/app tests/translate -q` — Expected: PASS (translate API tests still use the old
  route until Task 6 — if they fail on import, fix the import only).

### Task 6: HTTP APIs `/api/queue` and `/api/slide`

**Files:**
- Create: `src/code/app/api/queue.py`, `src/code/slide/api.py`, `src/code/slide/schemas.py`, `tests/slide/test_api.py`,
  `tests/app/test_queue_api.py`
- Modify: `src/code/app/api/schemas.py` (`RunIn`, `LaneIn`), `src/code/app/api/app.py`, `src/code/translate/api.py`
  (queue routes removed), `src/code/translate/schemas.py` (`RunIn` removed), `tests/translate/test_api.py`

**Interfaces:**
- `RunIn(kind: Literal["translate", "slide"], year ≤10, title ≤300, steps ≤5, keys list ≤500, model ≤20,
  options: dict[str, bool | int | str])`; `LaneIn(lane: Literal["ai", "quick"])`.
- `/api/queue`: GET → snapshot; POST RunIn → `queue.add` then `runs.remember`; DELETE `/{run_id}`; POST `/stop`,
  `/resume` with LaneIn. `app.state.queue = RunQueue(ROOT_DIR, build=…commandFor, laneOf=runs.laneOf,
  onStop=…afterStop)`; lifespan → `shutdown()`.
- `/api/slide` (needAdmin): `GET /books`, `GET /books/{year}/{title}`, `GET …/chapters/{key}/slides`,
  `GET …/chapters/{key}/pdf` (`application/pdf`, inline, `Cache-Control: no-cache`), `GET …/chapters/{key}/pptx`
  (attachment, file name `<T>_<k>.pptx`), `POST …/open` with `OpenIn(what: Literal["folder","section","pptx"], key)`.

- [ ] **Step 1: Failing tests**
  - `tests/slide/test_api.py`: `test_viewer_forbidden` (403 on every slide route), `test_detail_and_files` (pdf 404
    before, 200 inline after; pptx attachment named `X_01.pptx`; slides list), `test_special_title_download`
    (`C# & Tips' v1.0`), `test_bad_paths_rejected` (`..%2F`, unknown key → 404/422), `test_open` (opener faked).
  - `tests/app/test_queue_api.py`: invalid translate steps "6" → 422; slide template "nope" → 422; valid slide run
    (queue `build` swapped for validate-then-`python -c pass`) → 200, `book.toml` gets `slide_template`; GET has
    `lanes`; `stop` on idle lane → 422; viewer → 403.
  - `tests/translate/test_api.py`: queue checks moved to `/api/queue` with `kind: "translate"`; `/api/translate/queue` → 404/405.
- [ ] **Step 2: Run** `pytest tests/slide/test_api.py tests/app tests/translate/test_api.py -q` — Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run** the full suite — Expected: PASS.

### Task 7: Shared queue panel (web)

**Files:**
- Create: `src/code/app/web/js/queue.js` (replaces `js/translate/queue.js`), `tests/web/queue.test.mjs`
- Modify: `js/translate/{api,list,book,process}.js` (imports, `kind: "translate"`), `css/translate.css` (lane layout)

**Interfaces:**
- `queue.js` exports `renderQueue(el, onRunEnd)`, `addRun(run)`, `runName(run) -> string`
  (`"Dịch · <title> · bước 34 · chương 01, 02 · codex"` / `"Slide · …"`), `qapi` (`snapshot, add, drop, stop(lane),
  resume(lane)`). Panel: two lanes side by side ("Làn AI" — dịch, tóm tắt, soạn slide; "Làn nhanh" — DOCX, PPTX,
  PDF…), each with state, Dừng / Chạy tiếp, current run + live log, waiting list; one "Đã xong gần đây" list.
- [ ] **Step 1: Failing test** `queue.test.mjs`: `runName` for a translate and a slide run (exact strings above).
- [ ] **Step 2: Run** `node --test tests/web/queue.test.mjs` — Expected: FAIL.
- [ ] **Step 3: Implement**; delete `js/translate/queue.js`.
- [ ] **Step 4: Run** node tests — PASS; browser check (Task 9) covers the panel.

### Task 8: Slide pages (web)

**Files:**
- Create: `js/slide/{api,status,index,list,book,process,viewer}.js`, `css/slide.css`, `tests/web/slidestatus.test.mjs`
- Modify: `index.html` (`<main id="slide-page">`, slide.css), `js/main.js` (area slide → `renderSlide`),
  `js/shell/soon.js` (drop slide)

**Interfaces:**
- `status.js` (pure): `STEP_COLS = [["done","Duyệt"],["md","MD"],["sum","Tóm tắt"],["section","Nội dung"],
  ["pptx","PPTX"],["pdf","PDF"]]`; `cellOf(ch, step) -> {mark, cls, title}` (pdf: "✓" yes / "⟳" stale / "–" none);
  `defaultPicks(chapters) -> string[]` (approved and PDF missing or stale); `redoWarning(keys, steps) -> string | null`
  (overwrite with steps ∩ 2–4 → "Làm lại bước … cho chương …? Bản cũ được chép vào slide/_old/ trước khi ghi đè.");
  `otherTemplate(ch, template) -> boolean`.
- Pages: list (queue panel + one card per book: Duyệt n/N, Slide n, PDF n with a stacked bar), book page (back,
  header, tabs Xem / Xử lý, remembered in `slideView`), Xử lý (queue panel, run form: steps 1–5 all ticked, model,
  template, Làm lại, more options; table chapter × 6 steps; unapproved rows dimmed and not selectable with
  "Duyệt ở Translate"; "khác template" badge; actions Xem, Mở nội dung, Mở PPTX; no pick = all approved chapters),
  Xem (chapter list toggle `slideToc`, PDF iframe `…/pdf?v=<updated>#page=N&view=FitH`, slide list with notes, click
  → jump + highlight, bar: ‹ Trước · template · n slide · cập nhật · Tải PPTX · Tải PDF · Mở PDF tab mới · Sau ›;
  PPTX without PDF → "Chưa có PDF" + Xuất PDF (queues step 5); narrow screens: slide list under the PDF).
- [ ] **Step 1: Failing test** `slidestatus.test.mjs` for `cellOf`, `defaultPicks`, `redoWarning`, `otherTemplate`.
- [ ] **Step 2: Run** node tests — FAIL.
- [ ] **Step 3: Implement** pages + CSS.
- [ ] **Step 4: Run** node tests — PASS.

### Task 9: Docs and real checks

**Files:** `guide/slide/slide.md` (rewrite: folders, CLI 5 steps, templates, PowerPoint rules, `_old`, web page),
`guide/slide/step/14_app_slide.md` (status + what differs), `guide/trans/translate.md` (shared queue).
- [ ] Real PowerPoint export (Task 2 step 4) on this machine.
- [ ] Browser check (temp server on 8766, temp management DB, random admin password in env only, scratch data dir with
  one book: approved DOCX, generated PPTX via `base_red`, PDF from real PowerPoint): list, Xử lý table, queue lanes,
  enqueue step 5, Xem with PDF + slide click → page changes, downloads; phone width without sideways scroll; no
  console errors. Delete the Edge profile afterwards.
- [ ] Full suite green.
