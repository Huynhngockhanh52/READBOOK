# Thẻ Đọc song ngữ — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (người dùng chọn Native, không commit).

**Goal:** Thẻ Đọc có hai chế độ Tiếng Việt | Song ngữ; Song ngữ hiện bản Anh (`trans/text/`) cạnh bản Việt, khớp hàng ở heading.

**Architecture:** Server làm sạch bản Anh (`cleanOriginal`) trong `readChapter`. Phía web: `markdown.js` xuất `blocks()`;
module thuần `bilingual.js` ghép heading (quy hoạch động + lấp khoảng bằng nhau) và cắt hai bên thành các hàng;
`reader.js` vẽ nút chế độ và các hàng.

**Tech Stack:** Python 3.12 (pytest), JS ES modules (node --test), CSS.

**Spec:** `guide/trans/step/13_reader_bilingual.md`

## Global Constraints

- Không sửa file trên đĩa của sách (`text/`, `md/`…); làm sạch chỉ khi trả qua API.
- Mọi chữ hiển thị đi qua `blocks()` của `markdown.js` (đã escape); không đưa HTML thô của sách vào trang.
- Không commit. Test: `.venv/Scripts/python -m pytest -o addopts="" -q -p no:cacheprovider` (gồm node test qua wrapper).
- Chữ trên giao diện tiếng Việt: "Tiếng Việt", "Song ngữ", "English", "Chưa có bản gốc (bước 2)."
- `storage` key: `readerMode` với giá trị `"vi"` | `"bi"`; mặc định `"vi"`.

## Review Focus

1. Số giống nhau nhưng khác nghĩa (`Figure 1-1` vs `1.1 …`) không được ghép — test ở Task 2.
2. Mỗi khối của mỗi bên xuất hiện đúng một lần, đúng thứ tự, kể cả khi không ghép được heading nào — test ở Task 2.
3. Heading lặp lại (Problem/Solution/Discussion nhiều lần) ghép theo thứ tự, không chéo — test ở Task 2.
4. Không có bản gốc → chế độ Song ngữ vẫn hiện bản Việt, kèm lời nhắc — kiểm bằng trình duyệt ở Task 3.
5. Bản Anh có `<script>` / HTML → vẫn là chữ — có sẵn test của `markdown.js`; Task 2 dùng đúng `blocks()`.

---

### Task 1: Làm sạch bản Anh phía server

**Files:** Modify `src/code/translate/service.py` (readChapter); Test `tests/translate/test_service.py`

**Interfaces:** Produces `cleanOriginal(text: str) -> str`; `readChapter(...)["original"]` đã làm sạch (hoặc `None`).

- [ ] Test `test_clean_original`: `"that idx_5f30448eexecute the"` → `"that execute the"`; `"**O****rchestrator**"` →
  `"**Orchestrator**"`; `"a **b** c"` giữ nguyên.
- [ ] Test `test_read_chapter_original_is_cleaned`: `text/<k>.txt` chứa `idx_0123abcdword` → `original` không còn `idx_`,
  file trên đĩa không đổi.
- [ ] Chạy → FAIL (chưa có `cleanOriginal`).
- [ ] Viết `cleanOriginal`: bỏ `idx_[0-9a-f]{8}`; `(?<=\w)\*{4}(?=\w)` → rỗng. `readChapter` dùng nó.
- [ ] Chạy → PASS.

### Task 2: Ghép heading và cắt hàng (`bilingual.js`)

**Files:** Modify `src/code/app/web/js/translate/markdown.js` (export `blocks`); Create `src/code/app/web/js/translate/bilingual.js`;
Test `tests/web/bilingual.test.mjs`

**Interfaces:** Produces
- `blocks(md: string, opts) -> string[]` (đã có, nay export).
- `outline(blocks: string[]) -> {block: number, level: number, text: string, pos: number}[]` — heading của các khối
  `<hN>`; `pos` = số ký tự chữ trước khối / tổng (0–1).
- `headingScore(vi, en) -> number` — `-Infinity` khi hai bên đều có số mục mà không chung số nào.
- `alignHeadings(vi, en) -> [number, number][]` — cặp chỉ số trong hai mảng `outline`, tăng dần cả hai phía.
- `pairSections(viBlocks: string[], enBlocks: string[]) -> {vi: string[], en: string[]}[]` — các hàng.

Điểm (quyết định của plan):
- Số mục: token `\d+(?:[.\-–]\d+)*` và `[A-Z](?:\.\d+)+`, `–` coi như `-`, KHÔNG đổi `-` thành `.`. Cả hai có số: chung
  ít nhất một → +3 (bằng nhau hoàn toàn) hoặc +1; không chung → `-Infinity`.
- Chữ Latin chung: từ `[a-z]{3,}` (chữ thường, bỏ `s` cuối nếu dài > 3, bỏ stopword the/and/for/with/from/into/your/using/
  how/what/our/this/that/its) → `3 * 2*chung/(|a|+|b|)`.
- Từ điển (EN chứa khoá, VI chứa giá trị, so chữ thường) → +2.5: problem/vấn đề, solution/giải pháp, discussion/thảo luận,
  see also/xem thêm, summary/tóm tắt, questions/câu hỏi, references/tài liệu tham khảo, further reading/đọc thêm,
  chapter/chương, introduction/giới thiệu, conclusion/kết luận, appendix/phụ lục, exercises/bài tập, preface/lời nói đầu,
  technical requirements/yêu cầu kỹ thuật, overview/tổng quan, tip/mẹo, note/lưu ý.
- Vị trí: `max(-1, 1 - 4*|pv - pe|)`.
- Cặp chỉ được dùng khi điểm ≥ 1.5. DP cực đại tổng điểm, giữ thứ tự. Sau DP: giữa hai cặp liên tiếp (và trước cặp
  đầu / sau cặp cuối), nếu số heading chưa ghép hai bên bằng nhau thì ghép theo thứ tự, trừ cặp có điểm `-Infinity`.
- Hàng: hàng 0 là các khối trước cặp đầu (bỏ nếu cả hai bên rỗng); mỗi cặp mở một hàng mới tới cặp sau.

- [ ] Test `outline finds headings and positions`, `numbers: same section pairs, figure 1-1 never pairs with 1.1`,
  `repeated Problem/Solution pair in order`, `equal gaps between anchors are paired in order`,
  `rows keep every block once and in order` (cả khi không có heading nào), `no headings → one row`.
- [ ] Chạy `node --test tests/web/bilingual.test.mjs` → FAIL (chưa có module).
- [ ] Viết `bilingual.js`; export `blocks` trong `markdown.js`.
- [ ] Chạy → PASS; chạy cả `tests/web/*.test.mjs`.
- [ ] Đo trên 3 cuốn đang dịch (script trong scratchpad): số heading hai bên, số cặp mỗi chương.

### Task 3: Giao diện thẻ Đọc + tài liệu

**Files:** Modify `src/code/app/web/js/translate/reader.js`, `src/code/app/web/css/translate.css`, `guide/trans/translate.md` (mục 4).

- [ ] Thanh đọc: nhóm hai nút `Tiếng Việt` | `Song ngữ` (`aria-pressed`), nhớ `readerMode`. Bỏ nút "Bản gốc", `.tr-original`,
  `.with-original`.
- [ ] Song ngữ: `div.tr-bi` gồm hàng tiêu đề cột ("Tiếng Việt" / "English") và các `div.tr-bi-row` > `div.tr-page.tr-bi-vi`,
  `div.tr-page.tr-bi-en[lang=en]`, `button.tr-bi-more` "English". Không có `original` → `p.tr-warn` "Chưa có bản gốc (bước 2)."
  rồi bản Việt như chế độ Tiếng Việt.
- [ ] CSS: hàng là lưới 2 cột; khối đầu mỗi cột `margin-top: 0`; bản Anh màu `color-mix(in srgb, var(--ink) 80%, var(--surface))`;
  `≤ 1100px`: 1 cột, bản Anh ẩn trừ khi hàng có `.open`, nút English chỉ hiện ở đây.
- [ ] Tài liệu: sửa dòng "Bản gốc" ở `guide/trans/translate.md` mục 4.
- [ ] Chạy cả bộ pytest → PASS. Kiểm bằng Edge headless (chụp 2 chế độ, màn rộng và hẹp); xoá profile tạm sau khi chụp.
