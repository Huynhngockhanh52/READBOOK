# Terminology — Giai đoạn A (không AI) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build Terminology phase A, with no AI:
- a notebook (sổ tay) per book;
- an Index extractor (step 1) and a merger (step 2) into a separate `terminology.db`;
- a change log;
- a `term` run kind in the shared queue;
- an admin API;
- a Terminology area with the tabs Sổ tay, Thuật ngữ, Bản đồ (tree / layers / network) and Xử lý (+ Nhật ký);
- opening a PDF at a page.

**Architecture:**
- **New package** `src/code/terminology/`, split into keys, paths, changelog, notes, sync, db, extract, merge, scope, run, service and api. Files under `data/terminology/` are the source; `data/terminology/db/terminology.db` is rebuilt from them.
- **Queue:** the run kind `term` runs `terminology/run.py` through the shared RunQueue, the same pattern as `pipeline/`.
- **Web:** a new area `terminology` with ES modules under `js/terminology/`. Pure functions live in `status.js` and `map.js` and are tested with `node --test`. The map is drawn in hand-written SVG, ported from the approved preview.

**Tech Stack:** Python 3.12, FastAPI, SQLite, PyMuPDF (already installed), vanilla JS ES modules, `node --test`, pytest.

**Spec:** `guide/terminology/step/18_app_terminology.md`. The approved preview is `.superpowers/brainstorm/88-1795710751/content/terminology-preview-20.html`. Its Bản đồ code is the reference for task 12.

## Global Constraints

- Naming: functions are camelCase; variables are snake_case; names have at most 15 characters; loop variables have at most 5 characters (`.claude/CLAUDE.md`).
- Docs are written in Vietnamese and keep the English technical terms.
- Never write to `BOOKS/`, `datas/` or `data/<year>/<book>/` (Translate folders). Terminology only reads them.
- Admin only: every route uses `needAdmin`. The `areasFor()` admin list gets `terminology`.
- No new third-party package and no downloaded JS. Use only PyMuPDF, Pillow and the standard library.
- No git commits (the user's rule).
- Write every file under `data/terminology/` atomically: write a temporary file, then `os.replace`.
- Key: `termKey(name) = sha1(normKey(name)).hexdigest()[:10]`, where `normKey` = Unicode NFC → lower() → remove all whitespace and `-`.
- `status` values: `NON` (default when empty, meaning chưa xem), `CHUA` (chưa hiểu, đang học), `HIEU` (đã hiểu). Matching is case-insensitive; the canonical form is upper case.
- Notebook path is `data/terminology/notes/<stem>.md`. Other paths: `index/<stem>.json`, pasted Index `index/<stem>.txt`, `merges.json`, `logs/changes-YYYY-MM.log`, `db/terminology.db`.
- UI follows the compact layout (12px gutter). Cluster colours use dataviz slots 1–8 in fixed order (light and dark values as in the preview). Labels use the ink colour, never the series colour.
- Terminology does not read the table of contents for terms (no `toc` source).

## Review Focus

1. A notebook edited outside the app (CRLF, BOM, extra blank lines, multi-line definition, lower-case status) must come back byte-for-byte identical except for the `key:` values the app fills in. Task 3 tests this.
2. Two-column Index pages with mirrored margins on even and odd pages, and an entry that wraps onto the next line, must never merge a left-column line into a right-column entry. Task 6 tests this.
3. A book with no Index bookmark and no `.txt` file must be skipped by step 1 with one log line, never crash. Its notebook entries must still reach the DB in step 2. Tasks 6 and 7 test this.
4. Saving a notebook entry after the file changed on disk since the client loaded it must return 409 and leave the file untouched. Task 9 tests this.
5. After deleting `terminology.db`, step 2 must rebuild the same terms, mentions and links. A notebook entry removed from the file must be logged with its old definition. Tasks 4 and 7 test this.

---

## File structure

| File | Responsibility |
|---|---|
| `src/code/terminology/__init__.py` | package marker |
| `terminology/keys.py` | `normKey`, `termKey`, `aliasForms` (plural / acronym forms used by merge) |
| `terminology/paths.py` | `TermPaths`: every path under `data/terminology/`, `writeAtomic` |
| `terminology/changelog.py` | append and read `logs/changes-YYYY-MM.log` |
| `terminology/notes.py` | pure parse / fill keys / skeleton / edit of one notebook text |
| `terminology/db.py` | open and create `terminology.db` (schema, user_version) |
| `terminology/sync.py` | notebook files → DB mentions(source='note') + diff → change log + snapshot |
| `terminology/extract.py` | step 1: PDF / EPUB / `.txt` Index → `index/<stem>.json` |
| `terminology/merge.py` | step 2: all index JSON + notebooks + `merges.json` → DB |
| `terminology/scope.py` | read-only `library.db`: field tree, books of a field |
| `terminology/run.py` | CLI for steps 1–2 (exit codes 0 / 1 / 130) |
| `terminology/service.py` | `commandFor(settings, run)` for the queue |
| `terminology/api.py` | `/api/terms` router |
| `app/config.py` | `Settings.term_dir` property |
| `app/api/app.py`, `app/api/schemas.py`, `app/services/runs.py` | wiring for the `term` kind and the router |
| `app/web/index.html`, `js/main.js`, `js/shell/areas.js`, `js/shell/soon.js`, `js/queue.js` | wiring for the area and the queue label |
| `app/web/js/terminology/{api,status,index,notes,terms,process,map}.js`, `app/web/css/terminology.css` | the UI |
| `.gitignore` | keep `/data/*` ignored (`data/terminology/` must stay ignored) |
| `tests/terminology/…`, `tests/app/test_terminology_api.py`, `tests/web/terminology.test.mjs` | tests |
| `guide/terminology/terminology.md` | user guide (Vietnamese) |

---

### Task 1: Keys, paths, settings

**Files:**
- Create: `src/code/terminology/__init__.py`, `terminology/keys.py`, `terminology/paths.py`
- Modify: `src/code/app/config.py` (add the property `term_dir`)
- Test: `tests/terminology/__init__.py`, `tests/terminology/test_keys.py`

**Interfaces:**
- Produces:
  - `normKey(name: str) -> str`
  - `termKey(name: str) -> str` (10 hex characters)
  - `aliasForms(name: str) -> list[str]`: normKeys this name may also be known by:
    - simple singular of the last word (`ies`→`y`; drop a final `s` unless the word ends in `ss`, `us`, `is` or `ics`, or is ≤ 3 characters);
    - for `X (Y)`: both `X` and `Y` when one of them is an acronym (2–8 characters, mostly upper case in the original text).
  - `TermPaths(root: Path)` with the attributes `notes`, `index`, `terms`, `scopes`, `figures`, `logs`, `db_file`, `merges`, and `TermPaths.make()` creating the folders.
  - `writeAtomic(path: Path, text: str) -> None`: UTF-8, no BOM unless the caller passes the text with one.
  - `Settings.term_dir -> Path`: `(translate_dir or root/"data") / "terminology"`.

- [ ] **Step 1: Write the failing tests**

```python
def test_key_ignores_case_space_and_dash():
    assert normKey("Multi-Head  Attention") == "multiheadattention"
    assert termKey("Attention Mechanism") == termKey("attention mechanism") == hashlib.sha1(b"attentionmechanism").hexdigest()[:10]
    assert len(termKey("x")) == 10

def test_key_nfc():
    assert termKey("cách") == termKey("cách")

def test_alias_forms():
    assert "llm" in aliasForms("LLMs")
    assert "agent" in aliasForms("agents") and "process" in aliasForms("process")
    forms = aliasForms("large language models (LLMs)")
    assert "largelanguagemodel" in forms and "llm" in forms
    assert aliasForms("analysis") == ["analysis"]

def test_paths(tmp_path):
    p = TermPaths(tmp_path); p.make()
    assert p.db_file == tmp_path / "db" / "terminology.db" and p.notes.is_dir() and p.logs.is_dir()
```

- [ ] **Step 2: Run** `.venv/Scripts/python -m pytest tests/terminology/test_keys.py -q`. Expected: FAIL (`ModuleNotFoundError: terminology`).
- [ ] **Step 3: Implement** `keys.py`, `paths.py` and `Settings.term_dir` as described in Interfaces.
- [ ] **Step 4: Run** the same command. Expected: PASS.
- [ ] **Step 5: Ledger line.** No commit.

### Task 2: Change log

**Files:**
- Create: `terminology/changelog.py`
- Test: `tests/terminology/test_changelog.py`

**Interfaces:**
- Produces:
  - `logChange(paths: TermPaths, kind: str, *parts: str, when: datetime | None = None) -> str`: appends one line `YYYY-MM-DD HH:MM:SS␣␣kind␣␣part1␣␣part2…` to `logs/changes-YYYY-MM.log` and returns the line. `kind` is one of `notes`, `merge`, `index`, `ai`.
  - `readLog(paths: TermPaths, q: str = "", limit: int = 300) -> list[str]`: newest first, across months. `q` matches case-insensitively and ignores Vietnamese accents (fold with NFD + strip combining marks).

- [ ] **Step 1: Write the failing tests**

```python
def test_append_and_read_newest_first(tmp_path):
    p = TermPaths(tmp_path); p.make()
    logChange(p, "notes", "Book A", "Ch.3", "x [abc]", "status: NON → CHUA", when=datetime(2026, 11, 27, 21, 4, 12))
    logChange(p, "merge", "rag → retrievalaugmentedgeneration", "GỘP", when=datetime(2026, 12, 1, 8, 0, 0))
    assert (p.logs / "changes-2026-11.log").read_text(encoding="utf-8").startswith("2026-11-27 21:04:12  notes  Book A")
    rows = readLog(p)
    assert rows[0].startswith("2026-12-01") and len(rows) == 2
    assert readLog(p, q="gop") == [rows[0]]          # accent-insensitive
```

- [ ] **Step 2: Run** `pytest tests/terminology/test_changelog.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.** Append with `open(..., "a", encoding="utf-8", newline="\n")`. Appending one line at a time is enough; the file is never rewritten.
- [ ] **Step 4: Run.** Expected: PASS.

### Task 3: Notebook text (pure)

**Files:**
- Create: `terminology/notes.py`
- Test: `tests/terminology/test_notes.py`

**Interfaces:**
- Produces:
  - `Entry` (dataclass): `name`, `key`, `page`, `category`, `status`, `definition`, `chapter`.
    - `page`: int or None, the printed page.
    - `status`: the canonical `NON`, `CHUA` or `HIEU`.
    - `definition`: the text after `definition:` plus the following lines indented by at least 2 spaces, joined with `\n`, stripped.
  - `Notebook` (dataclass): `book_id`, `chapters: list[str]`, `entries: list[Entry]`, `dups: list[str]`. `dups` holds keys seen a second time; only the first entry with a key is kept.
  - `parseNotes(text: str) -> Notebook`
  - `fillKeys(text: str) -> tuple[str, list[str]]`: returns the new text and the names whose key was added. For an entry with an empty or missing `- key:` line, it writes `- key: <termKey(name)>` (replacing the empty line, or inserting a line right after `### name`). It changes nothing else: newline style (CRLF / LF), BOM and every other byte stay as they were.
  - `makeSkeleton(stem: str, chapters: list[str]) -> str`: front matter `book_id: <stem>`, then one `## <chapter>` per chapter.
  - `setEntry(text: str, chapter: str, name: str, fields: dict[str, str], old: str | None = None) -> str`:
    - adds a new entry at the end of `chapter` (creating the chapter heading at the end of the file when missing), or updates entry `old` (by name; for a rename, `old` is the previous name and the key line is emptied so that `fillKeys` re-creates it);
    - writes the fields `key`, `page`, `category`, `status` and `definition` in this order;
    - keeps the surrounding text unchanged.
  - `dropEntry(text: str, name: str) -> str`
- Notebook format (from the spec):

```markdown
---
book_id: <stem>
---
## Ch.3 · Looking Inside Large Language Models

### attention mechanism
- key: a3f9c1e2b7
- page: 74
- category: Kiến trúc Transformer
- status: NON
- definition: Cơ chế để mô hình nhìn sang các từ khác …
  dòng tiếp theo của định nghĩa
```

- [ ] **Step 1: Write the failing tests**
  - `test_parse_fields_and_chapter`: two chapters and three entries; `status: hieu` → `HIEU`; an empty status → `NON`; `page: 74` → 74; a two-line definition is joined.
  - `test_fill_keys_changes_only_key_lines`: input with CRLF and a BOM, and one entry missing its key line and one with `- key:` empty. After `fillKeys`, deleting the two key values gives back the input bytes exactly, and `parseNotes(out).entries[i].key == termKey(name)`.
  - `test_fill_keys_keeps_existing_key`: an entry with `- key: 0000000000` keeps it (the user's value wins; the mismatch is the sync's concern).
  - `test_duplicate_key_first_wins`: two `### RAG` entries → one entry, `dups == [termKey("RAG")]`.
  - `test_set_entry_add_update_rename`:
    - adding to a new chapter creates `## Ch.9`;
    - updating `status` changes only that line;
    - a rename writes `### new name` with an empty key, and `fillKeys` then gives the new hash.
  - `test_skeleton`: `makeSkeleton("Book", ["Ch.1 · Intro", "Ch.2 · X"])` parses back to two chapters and no entries.
- [ ] **Step 2: Run** `pytest tests/terminology/test_notes.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement** line by line (no regex over the whole file). Detect the newline style with `"\r\n" in text`.
- [ ] **Step 4: Run.** Expected: PASS.

### Task 4: Database and notebook sync

**Files:**
- Create: `terminology/db.py`, `terminology/sync.py`
- Test: `tests/terminology/test_sync.py`

**Interfaces:**
- Produces:
  - `openDb(path: Path) -> sqlite3.Connection`. It creates the tables when `user_version == 0`, sets `row_factory = sqlite3.Row`, and turns on WAL. Tables:
    - `terms(key TEXT PRIMARY KEY, name TEXT NOT NULL, category TEXT, level INTEGER)`
    - `mentions(key TEXT NOT NULL, book TEXT NOT NULL, chapter TEXT, page INTEGER, source TEXT NOT NULL CHECK (source IN ('note','index')), parent TEXT, status TEXT)`, with an index on `key` and an index on `book`
    - `links(a TEXT, b TEXT, type TEXT CHECK (type IN ('see','sub','co')), weight INTEGER DEFAULT 1, PRIMARY KEY (a,b,type))`
    - `aliases(alias TEXT PRIMARY KEY, key TEXT NOT NULL)`
    - `notebooks(book TEXT PRIMARY KEY, hash TEXT, synced_at TEXT)`
  - `syncNotes(paths: TermPaths, con, only: list[str] | None = None) -> dict`, returning `{"changed": [stem], "errors": [msg]}`. For each `notes/*.md` whose sha1 differs from `notebooks.hash`, or for every stem in `only`:
    1. `fillKeys`, then write back atomically when it added keys;
    2. `parseNotes`;
    3. diff against the snapshot `db/snap/<stem>.json` (the last parsed entries, all fields, including `definition`, which is never stored in the DB tables) and log every difference:
       - `THÊM MỤC`;
       - `XOÁ MỤC (definition cũ: "…")`;
       - `<field>: old → new`;
       - removed + added in the same chapter with the same page → one line `old [k1] → new [k2]  ĐỔI TÊN?`;
       - every duplicate key → `TRÙNG KEY`;
    4. replace the book's `mentions` rows where `source='note'` (`status` = entry status, `parent` NULL);
    5. upsert `terms(key, name)` (the name from the notebook wins over the Index name; `category` from the notebook when it is not empty);
    6. write the snapshot and update `notebooks`.
  - `noteStem(path: Path) -> str`: the file stem.

- [ ] **Step 1: Write the failing tests**
  - `test_sync_inserts_mentions_and_fills_keys`
  - `test_sync_skips_unchanged_file`: the second call returns `changed == []`.
  - `test_sync_logs_field_change_and_delete_with_old_definition`
  - `test_sync_rename_hint`: rename `attention` → `attention mechanism` in the same chapter and on the same page; one log line contains `ĐỔI TÊN?`.
  - `test_db_rebuild_from_files`: delete the db file and the `db/snap` folder, then run `syncNotes` again → the same `mentions` rows. Deleting the snapshot logs everything as `THÊM MỤC`, which is acceptable.
- [ ] **Step 2: Run** `pytest tests/terminology/test_sync.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run.** Expected: PASS.

### Task 5: Scope (read-only library.db)

**Files:**
- Create: `terminology/scope.py`
- Test: `tests/terminology/test_scope.py` (uses the `settings` / `con` fixtures from `tests/conftest.py`, then inserts fields and books)

**Interfaces:**
- Produces:
  - `fieldTree(db_path: Path) -> list[dict]`: `[{id, name, depth, parent, books}]`, where `books` counts distinct books in the field or any field under it.
  - `booksOf(db_path: Path, field: int | None) -> list[dict]`: `[{stem, title, files: {"pdf": filename, "epub": filename}}]`. A book is in the field when one of its fields is the field or a descendant. `None` means every book.
  - `bookFile(sources_dir: Path, files: dict) -> Path | None`: prefer the PDF; look in `sources_dir` first, then search it recursively.
  - Opens `library.db` with `file:…?mode=ro`.

- [ ] **Step 1:** Tests: a book under a grandchild field is in the root's list; `fieldTree` counts are distinct; `booksOf(db, None)` returns every book.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run.** Expected: PASS.

### Task 6: Step 1, Index extraction

**Files:**
- Create: `terminology/extract.py`
- Test: `tests/terminology/test_extract.py`, with helpers in `tests/terminology/fakebook.py` that build PDFs with `pymupdf` `insert_text` at given x positions, page labels (`doc.set_page_labels`), and a TOC with an `Index` bookmark.

**Interfaces:**
- Produces:
  - `parseRefs(text: str) -> tuple[str, list[tuple[int, int]], list[str]]`: returns `(term, [(lo, hi)], see)`.
    - Separators: `, `, em-space or en-space, or at least 2 spaces.
    - Ranges: `123-125`, `123–5` → `(123, 125)`, with each range capped at lo+30.
    - Suffixes `f`, `t` and `n` are dropped.
    - `see` / `see also` text is split on `;`.
  - `indexRows(rows: list[tuple[int, int, int, str, list[int] | None]]) -> list[dict]`: the pure core. Each row is `(parity, column, x, text, link_pages)`; rows arrive already ordered by column and then y. It returns `[{name, level, parent, refs | pages, see}]` using the level rules of the spec:
    - indent ≤ 3 → level 0;
    - indent ≤ sub+3 → level 1, where sub is the most common indent in (3, 22];
    - deeper → a continuation when the previous entry has no refs and the next row is shallower, else level 2;
    - a numbers-only row continues the previous entry;
    - for EPUB, a links-only row adds its pages to the previous entry.
  - `pageMap(doc) -> Callable[[int], int | None]`: printed page → page index. Use page labels when at least 50% of the pages have a numeric label. Otherwise take the most common offset between the numbers printed in the header or footer and the page index, over 60 pages from 20% into the book.
  - `chapterOf(toc) -> list[tuple[int, str]]` and `chapterAt(chaps, page) -> str`: TOC level 1, or level 2 when level 1 has fewer than 6 entries and level 2 has more than twice as many.
  - `figuresOf(doc) -> list[dict]`: `{label, page_pdf, caption}` from lines matching `^(Figure|Fig\.|Hình)\s*\d+[-.]\d+\.?`.
  - `extractBook(path: Path, txt: Path | None, out: Path) -> dict`, returning `{"how": "pdf"|"epub"|"txt"|"none", "entries": n, "added": [...], "removed": [...]}`.
    - It writes `index/<stem>.json` = `{version: 1, src_mtime, how, entries: [{name, page_pdf, page_label, chapter, parent, see}], figures}`.
    - It returns `how == "none"` and writes nothing when there is neither an `Index` bookmark nor a `.txt` file.
    - It skips the book (`how` = the previous value, no rewrite) when `src_mtime` and `version` are unchanged and no `.txt` is newer than the JSON.
    - `added` / `removed` are names compared with the previous JSON (used for the change log).
- Algorithm notes:
  - Columns: on each page, split the x values at the largest gap when that gap is more than 18% of the page width. The base x is computed per (parity, column).
  - Drop header and footer lines: top 6% / bottom 7% of the page, shorter than 40 characters, containing a digit or "index".
  - Drop single-letter group headings and `Symbols` / `Numbers`.
  - For `.txt`, treat every line as a row of one column, indent = the number of leading spaces × 4, `page_pdf` = `pageMap(doc)(n)` when the book file exists, else None.

- [ ] **Step 1: Write the failing tests.** Each uses `fakebook.py`.
  - `test_refs_forms`:

    ```python
    parseRefs("measuring capabilities, importance of, 205-206") == ("measuring capabilities, importance of", [(205, 206)], [])
    parseRefs("building with OpenAI Agent  39–46, 82–87")[1] == [(39, 46), (82, 87)]
    parseRefs("A* planning  117, 118")[1] == [(117, 117), (118, 118)]
    parseRefs("tool use, 12-5")[1] == [(12, 15)]
    parseRefs("memory (see also agents; context)")[2] == ["agents", "context"]
    ```

  - `test_oreilly_two_columns_mirrored`: 2 index pages with different left margins; the left column has `agents, 12-15` / `  memory, 88` / a wrapped entry with its page numbers on the next line, and the right column has `zero-shot, 301`. Expect `memory.parent == "agents"`, the wrapped entry joined into one with its refs, and `zero-shot` never merged into a left-column entry.
  - `test_manning_wrap_continuation`: main 75 / sub 84 / wrap 96. A main entry with no refs followed by one deeper row, then a shallower row → a single joined entry.
  - `test_packt_header_with_subs`: `AutoGen` (no refs) followed by two rows at the sub indent → two children.
  - `test_page_labels_and_offset`: a book with labels maps 90 → index 111; a book without labels but with `90` printed in the footer of page index 111 maps by offset.
  - `test_no_index_no_txt_returns_none`
  - `test_txt_pasted_index`
  - `test_figures_listed`
  - `test_skip_when_unchanged_and_diff_names`
  - EPUB: `test_epub_link_rows` drives `indexRows` with `link_pages` rows (pure; no EPUB file needed).
- [ ] **Step 2: Run** `pytest tests/terminology/test_extract.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.** Silence MuPDF warnings with `pymupdf.TOOLS.mupdf_display_errors(False)`. For EPUB, a row's link pages are its `LINK_GOTO` links whose rect contains the row's vertical centre; the term text is the words to the left of the first link.
- [ ] **Step 4: Run.** Expected: PASS.

### Task 7: Step 2, merge

**Files:**
- Create: `terminology/merge.py`
- Test: `tests/terminology/test_merge.py`

**Interfaces:**
- Consumes: Task 1 `termKey` / `aliasForms`, Task 4 `openDb` / `syncNotes`, Task 6 JSON format.
- Produces:
  - `readMerges(paths) -> dict`: `{"merge": {aliasKey: targetKey}, "split": ["a|b"]}`. Missing file → empty.
  - `saveMerge(paths, alias: str, target: str)` and `saveSplit(paths, a: str, b: str)`: atomic write plus a change-log line `merge … GỘP` / `BỎ GỘP`.
  - `mergeAll(paths: TermPaths) -> dict`, returning `{"terms": n, "mentions": n, "links": n, "books": n}`. It rebuilds every `source='index'` row, `links`, `aliases` and the Index-only `terms` in one transaction, keeping notebook rows and notebook names. Steps:
    1. Collect every Index entry `(book, name, page_pdf, chapter, parent, see)`.
    2. Canonical key: build a map from each `aliasForms(name)` to its key. A name whose alias form equals another name's `normKey` joins that term; prefer the longer name as canonical, so `LLMs` joins `large language models (LLMs)`. Then apply `merges.json`: `merge` maps an alias to a target; a pair listed in `split` is never auto-joined.
    3. `terms` gets every Index term not already present (name = the most frequent surface form); a name from a notebook is never overwritten.
    4. `mentions` gets one row per (key, book, page) with `source='index'` and `parent` = the parent's key.
    5. `links`:
       - `see`: one per see target that resolves to a key;
       - `sub`: parent → child, when the child's key is also a level-0 term somewhere;
       - `co`: for every page, all pairs of keys on that page in the same book, kept when the pair occurs in at least 2 books, with `weight` = the number of books; keep the 6 strongest `co` links per key.
    6. `aliases`: every non-canonical form → key.
  - It runs `syncNotes` first, so notebook rows are fresh.

- [ ] **Step 1: Write the failing tests**
  - `test_plural_and_acronym_join`
  - `test_note_and_index_share_one_term` (one `terms` row, two `mentions` with sources `note` and `index`)
  - `test_merges_json_merge_and_split`
  - `test_co_needs_two_books`
  - `test_sub_and_see_links`
  - `test_rebuild_is_stable` (run twice → same counts; delete the db → same rows)
  - `test_book_without_index_still_has_notes`
- [ ] **Step 2: Run** `pytest tests/terminology/test_merge.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run.** Expected: PASS.

### Task 8: CLI and the `term` queue kind

**Files:**
- Create: `terminology/run.py`, `terminology/service.py`
- Modify:
  - `app/api/schemas.py`: `RunIn.kind` Literal adds `"term"`.
  - `app/services/runs.py`: `KINDS` adds `term`; `laneOf` sends `term` to `ai` when `steps` contains `3` or `4`, else `quick`; `commandFor` dispatches to `term_service`; `remember` does nothing for `term`.
  - `app/web/js/queue.js`: `KINDS.term = "Thuật ngữ"`; `runText` for `term` = `[options.scope_name || "cả thư viện", "bước " + steps, keys.length ? keys.length + " cuốn" : null]`.
- Test: `tests/terminology/test_run.py`, `tests/app/test_queue_api.py` (add tests), `tests/web/queue.test.mjs` (add a test)

**Interfaces:**
- Produces:
  - CLI `python src/code/terminology/run.py -s 12 [--books "stemA|stemB"] [--field ID] [--root DATA_TERM_DIR]`:
    - stems are separated by `|` (book names contain commas);
    - step 1 runs `extractBook` for each book of the field, or for the given stems, logging `[TRÍCH] <stem>: <how> · <n> mục` and one change-log line `index` when names changed;
    - step 2 runs `mergeAll` and logs `[GỘP] …`;
    - exit codes `0` OK, `1` any error (message `[LỖI] …`), `130` on KeyboardInterrupt (use `utils.steps` `EXIT_*`).
  - `service.commandFor(settings, run) -> list[str]`:
    - requires `run["year"] == "terms"`, `run["title"] == "Thuật ngữ"` and `steps` in `{"1", "2", "12"}`;
    - `options` keys allowed are `field`, `scope_name`, `model`, `redo`; others raise `ConfigError`;
    - the command passes `--root settings.term_dir`.
  - The web sends `{kind: "term", year: "terms", title: "Thuật ngữ", steps: "12", keys: [...stems], model: "codex", options: {field, scope_name}}`.

- [ ] **Step 1: Write the failing tests**
  - `test_run_steps_12_on_fake_books`: two fake PDFs in `settings.sources_dir`, library rows in one field → exit 0, two JSON files, `terminology.db` has the terms.
  - `test_run_bad_field_exits_1`
  - Queue: `test_term_run_quick_lane`, `test_term_run_rejects_other_title_or_steps`.
  - Node: `runName({kind:"term", steps:"12", keys:[], options:{scope_name:"AI Agents"}})` → `"Thuật ngữ · AI Agents · bước 12"`.
- [ ] **Step 2: Run** `pytest tests/terminology/test_run.py tests/app/test_queue_api.py -q` and `node --test tests/web/queue.test.mjs`. Expected: FAIL.
- [ ] **Step 3: Implement**, following `pipeline/run.py` and `pipeline/service.py`.
- [ ] **Step 4: Run.** Expected: PASS.

### Task 9: API `/api/terms`

**Files:**
- Create: `terminology/api.py`
- Modify: `app/api/app.py` (`include_router`)
- Test: `tests/app/test_terminology_api.py`

**Interfaces:**
- Every route uses `Depends(needAdmin)`. Paths come from `TermPaths(settings.term_dir)`. Errors are `HTTPException` with a Vietnamese `detail`.

| Route | Returns / does |
|---|---|
| `GET /api/terms/fields` | `fieldTree` |
| `GET /api/terms/books?field=` | `booksOf`, plus per book `index: how`, `entries`, `notes: n`, `chua: n` |
| `GET /api/terms/notes/{stem}` | `{book_id, chapters, entries, hash}`. Creates the skeleton from the book's TOC (`chapterOf`) when the file is missing, then runs `syncNotes(only=[stem])` |
| `PUT /api/terms/notes/{stem}` | body `{hash, chapter, name, old?, fields}` → `setEntry` + `fillKeys` + atomic write + `syncNotes`. **409** `"File vừa được sửa ở nơi khác, tải lại"` when `hash` differs from the file's current sha1 |
| `DELETE /api/terms/notes/{stem}/{name}?hash=` | `dropEntry`, with the same 409 rule |
| `GET /api/terms/list?field=&q=&source=&status=&book=&limit=` | rows `{key, name, category, books, sources, status}`. `q` is accent-insensitive on name and aliases. `field` limits to mentions whose book is in the field |
| `GET /api/terms/item/{key}` | `{key, name, aliases, mentions: [{book, title, chapter, page, source, parent, status}], links: [{key, name, type, weight}], path: [parent names]}` |
| `GET /api/terms/graph?field=&min_books=` | `{nodes: [{key, name, books, cluster, level}], links: [{a, b, type, weight}], clusters: [{id, name}]}`. In phase A `cluster` = the depth-2 field under `field` that holds most of the term's books (`clusters` = those fields, in tree order, at most 8 with the rest folded into "Khác"); `level` = 1 if books ≥ 14 and no `sub` parent, 3 if the term has a `sub` parent that itself has a parent, else 2 |
| `POST /api/terms/merge` | `{alias, target}` → `saveMerge` + `mergeAll` |
| `POST /api/terms/split` | `{a, b}` → `saveSplit` + `mergeAll` |
| `GET /api/terms/log?q=&limit=` | `readLog` |
| `GET /api/terms/open?book=&page=` | the book's PDF via `FileResponse(..., content_disposition_type="inline")`. The client appends `#page=N` (N = `page_pdf + 1`). EPUB → 415 `"Sách EPUB chưa mở được theo trang (giai đoạn C)"` |

- [ ] **Step 1: Write the failing tests**
  - `test_viewer_forbidden` on every route;
  - `test_notes_created_from_toc`;
  - `test_put_entry_then_get`;
  - `test_put_with_stale_hash_409_file_untouched`;
  - `test_rename_moves_key`;
  - `test_list_filters_and_accentless_search`;
  - `test_graph_shape`;
  - `test_merge_then_split`;
  - `test_open_pdf_inline`;
  - `test_log_returns_lines`.
- [ ] **Step 2: Run** `pytest tests/app/test_terminology_api.py -q`. Expected: FAIL.
- [ ] **Step 3: Implement.** `terminology.db` is opened per request with `openDb`; there is no long-lived connection.
- [ ] **Step 4: Run.** Expected: PASS.

### Task 10: Web area and the Sổ tay tab

**Files:**
- Create: `js/terminology/api.js`, `js/terminology/status.js`, `js/terminology/index.js`, `js/terminology/notes.js`, `css/terminology.css`
- Modify:
  - `index.html`: area button `Terminology`, `<main id="terminology-page">`, stylesheet link;
  - `main.js`: wire like `pipeline`;
  - `shell/areas.js`: `AREAS` adds `terminology` (admin only);
  - `shell/soon.js`: drop it if listed.
- Test: `tests/web/terminology.test.mjs`

**Interfaces:**
- `status.js` (pure, tested) produces:
  - `fold(s)`: lower case, NFD, strip combining marks, `đ`→`d`;
  - `STATUS = {NON: "Chưa xem", CHUA: "Chưa hiểu", HIEU: "Đã hiểu"}`;
  - `statusNext(s)`: cycles NON → CHUA → HIEU → NON;
  - `groupByChapter(entries, chapters)`: `[{chapter, entries}]` in file order, with empty chapters kept.
- `index.js`: `renderTerminology(el)` draws the tabs `Sổ tay | Thuật ngữ | Bản đồ | Xử lý`, remembering the tab in `storage("termTab")`.
- `notes.js`:
  - book picker: search plus a field filter, from `/books`;
  - layout: chapter list on the left; entries of the chapter on the right as rows `name · page · category · status chip · definition (2 lines)`;
  - **Thêm nhanh**: a row with name, page, definition, chapter select;
  - inline edit, **Đổi tên**, **Xoá** (confirm);
  - a status chip click → `statusNext`;
  - every save sends `hash`; on 409, a toast with **Tải lại**;
  - "Mở trang" opens `/api/terms/open?book=…#page=N` in a new tab.

- [ ] **Step 1:** Node tests for `fold("Kỹ thuật Đa agent") === "ky thuat da agent"`, `statusNext`, `groupByChapter`.
- [ ] **Step 2: Run** `node --test tests/web/terminology.test.mjs`. Expected: FAIL.
- [ ] **Step 3: Implement.** Compact layout. Status chip colours: NON grey, CHUA orange (`--reading`), HIEU green (`--done`).
- [ ] **Step 4: Run.** Expected: PASS. Run `node --check` on every new file.

### Task 11: Thuật ngữ and Xử lý tabs (+ Nhật ký)

**Files:**
- Create: `js/terminology/terms.js`, `js/terminology/process.js`
- Test: `tests/web/terminology.test.mjs` (add tests)

**Interfaces:**
- `terms.js`:
  - table from `/list`, with filters for field, source (Tất cả / Bạn ghi / Index), status and book, and accent-insensitive search with a 250 ms debounce;
  - a row click opens the detail panel from `/item/{key}`: name, aliases, mentions grouped by book (each with **Mở trang**), links grouped by type, **Gộp vào…** (pick a target via search → `POST /merge`) and **Bỏ gộp** for an alias.
- `process.js`:
  - field select (from `/fields`) or book checklist (from `/books`), showing per book `Index: pdf/epub/txt/không có`, the number of entries and the notebook count;
  - **Chạy bước 1–2** → `addRun({kind:"term", year:"terms", title:"Thuật ngữ", steps:"12", keys, model:"codex", options:{field, scope_name}})`, with the run button disabled while a `term` run is live (reuse `runFor`-style logic: same year / title);
  - the shared queue panel (`renderQueue`);
  - **Nhật ký** box from `/log?q=`.
- Pure helper `runPayload(field, fieldName, stems)` in `status.js` builds that body.

- [ ] **Step 1:** Node test `runPayload(216, "AI Agents", ["A","B"])` deep-equals the body above with `keys: ["A","B"]`.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.**
- [ ] **Step 4: Run.** Expected: PASS.

### Task 12: Bản đồ tab (Cây phân tầng / Tầng học / Mạng liên kết)

**Files:**
- Create: `js/terminology/map.js` (pure layout functions), `js/terminology/mapview.js` (DOM / SVG)
- Test: `tests/web/terminology.test.mjs` (add tests)

**Interfaces:**
- `map.js` (pure) produces:
  - `buildTree(nodes, links, clusters) -> {par, kids, lvl}`:
    - `par[key]` = the parent through a `sub` link in the same cluster, choosing the parent with the most books;
    - `kids` has the keys `root`, `c<i>` and `t<key>`;
    - `lvl` = the API `level`.
  - `treeLayout(kids, open: Set, visible: (id) => bool) -> {pos: {id: {x, y, dep, open}}, leaves}`: tidy tree with column x = [0, 150, 350, 560, 760] and row height 24.
  - `placeLabels(items, obstacles) -> Map(id → spot)`: spots in the order right, left, top, bottom, then the four diagonals; items in priority order; a label never overlaps a placed label or a node circle (preview algorithm).
  - `forceStep(state)`: one tick of the preview's force layout (repulsion with elliptical collision, springs with intra/inter-cluster rest lengths 80/180, cluster anchors on an ellipse).
- `mapview.js` ports the preview's three views and interactions:
  - search, "Số cuốn ≥", link-type toggles, cluster legend toggles, "Quanh thuật ngữ";
  - tree: "Mở hết / Thu gọn", and cross links in right-hand lanes past the widest label;
  - tier view: arrows (lower tier → higher);
  - the side panel shows the breadcrumb, `Tầng`, the mentions with **Mở trang**, and the links.
  - Data comes from `/graph` and `/item/{key}`.

- [ ] **Step 1: Write the failing tests**
  - `treeLayout`: a parent's y is the midpoint of its first and last child; a closed node is a leaf.
  - `placeLabels`: two items at the same point get different spots; an item boxed in on all 8 spots is hidden.
  - `buildTree`: a cross-cluster `sub` link does not create a parent.
- [ ] **Step 2: Run.** Expected: FAIL.
- [ ] **Step 3: Implement.** Port the code from the preview (`terminology-preview-20.html`) into the two files.
- [ ] **Step 4: Run.** Expected: PASS.

### Task 13: Docs, browser check, full suite

**Files:**
- Create: `guide/terminology/terminology.md` (user guide in Vietnamese: notebook format, statuses, steps 1–2, map, log, the `.txt` pasted Index)
- Modify:
  - `.claude/CLAUDE.md`: one rule line for Terminology, pointing to the design;
  - `guide/terminology/step/18_app_terminology.md`: an "Đã làm (giai đoạn A)" section;
  - memory `readbook-app-plan.md`.

- [ ] **Step 1: Full suite.** Run `.venv/Scripts/python -m pytest -q` and `node --test tests/web/*.test.mjs`. Expected: all pass.
- [ ] **Step 2: Browser check.** Headless Edge on a scratch copy:
  - scratch data: 2 fake books and a library DB;
  - intercept `POST /api/queue`;
  - walk Sổ tay add / rename / status / 409, Thuật ngữ search and merge, Bản đồ in all 3 views and in dark mode, and Xử lý run payload plus Nhật ký;
  - no JS errors;
  - delete the Edge profile afterwards.
- [ ] **Step 3: Ledger.** Write the final lines in `.superpowers/sdd/18_app_terminology_plan/progress.md`.
- [ ] **Step 4: Hand off.** The user runs steps 1–2 on AI Agents themselves. No run on real books without the user saying so.
