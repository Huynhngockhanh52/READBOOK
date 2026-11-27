# 13. Lộ trình học (mũi tên) và trang Quản trị

File liên quan:
- `src/code/management/services/paths.py`: tạo, nạp, sửa lộ trình
- `src/code/management/repositories/links.py`: SQL của `book_links` và `path_branches`
- `src/code/app/db/migrate_003.sql`: 2 bảng mới
- `src/instructions/book_path.md`: prompt cho LLM
- `src/code/app/services/jobs.py`: chạy công cụ nền cho trang Quản trị
- `src/code/app/web/js/components/pathGraph.js`: vẽ sơ đồ, mũi tên chạy
- `src/code/app/web/js/components/roadmap.js` (`pathView`, `branchPanel`) và `components/admin.js`

![Luồng lộ trình học](images/so-do/07-lo-trinh.svg)

## Dữ liệu

**Nhánh** (branch) là lĩnh vực cấp 2, ví dụ `Malware & Reverse Engineering/Malware Analysis`. Mỗi cuốn thuộc đúng một nhánh: `branchMap()` lấy lĩnh vực **chính** của cuốn (dòng `book_fields` có `rowid` nhỏ nhất, cũng là lĩnh vực LLM ghi đầu tiên), rồi đi lên tới cấp 2. Cuốn gắn thẳng vào lĩnh vực cấp 1 thì nằm ở nhánh "(chung)".

| Bảng (migrate_003) | Cột | Ý nghĩa |
|--------------------|-----|---------|
| `book_links` | `field_id, from_id, to_id, note` | Một mũi tên "đọc `from` trước `to`" trong nhánh `field_id`. `UNIQUE(field_id, from_id, to_id)`, `CHECK(from_id != to_id)`, xoá sách thì xoá mũi tên theo (`ON DELETE CASCADE`). |
| `path_branches` | `field_id, by, md_hash, updated_at` | Ai viết lộ trình của nhánh: `claude` (LLM) hay `ban` (admin chỉnh tay); `md_hash` để biết file `.md` có đổi không. |

Giống phần tóm tắt (trang 11), **file Markdown là nguồn gốc dữ liệu**. Mỗi nhánh có một file `data/management/paths/<nhánh>.md`:

```markdown
---
field: AI Agents/Agent Foundations
by: claude
model: non-claude
date: 2026-11-13 10:20
---

# AI Agents/Agent Foundations

## Lộ trình
- AI Agents in Action (2025) -> AI Agents and Applications (2025): nắm khái niệm agent trước khi xây ứng dụng
```

Mỗi dòng dùng **tên file bỏ đuôi** (stem) nên đọc được bằng mắt và sửa được bằng editor. Tên file không chứa dấu `:`, nên `STEM_EDGE` tách được tên sách khỏi lý do.

## Tạo bằng LLM: `runPaths()`

1. `candidates()` chọn các nhánh có **ít nhất 2 cuốn đã có cấp độ**. Nhánh `by = ban` bị bỏ qua, trừ khi có `--force` (CLI) hoặc tick "Ghi đè" (web).
2. `pathInput()` viết danh sách sách cho prompt, mỗi dòng: `B123 | tên | năm | cấp độ | câu đầu của tóm tắt`. Dùng mã `B<id>` để LLM khỏi phải chép tên dài.
3. Gọi `utils.llm.makeBackend()` của READBOOK, giống `runSummary()`: mặc định `claude -p`, `--model codex`, hoặc `--api` (Gemini).
4. `parseEdges()` chỉ nhận dòng dạng `- B12 -> B34: lý do` có mã nằm trong nhánh. Sau đó `dropCycles()` giữ thứ tự LLM đưa ra và bỏ mũi tên:
   - nối một cuốn với chính nó, hoặc trùng;
   - tạo vòng lặp (`reaches(b, a)`);
   - làm một cuốn có hơn `MAX_IN = 3` mũi tên đi vào.
5. Ghi `data/paths/<nhánh>.md`, rồi `replaceLinks()` và `markBranch(..., "claude")` trong cùng một giao dịch.
6. Log ở `logs/spath.log` (`RunLog("path", ...)`).

Prompt `book_path.md` có các luật chính:
- nối từ cấp thấp lên cấp cao;
- không thêm mũi tên thừa (đã có A→B→C thì bỏ A→C);
- mỗi cuốn tối đa 2 mũi tên vào;
- hai bản của cùng một cuốn thì không nối với nhau;
- lý do tối đa 12 từ tiếng Việt.

```
.venv\Scripts\python -m app paths                                    # mọi nhánh đủ điều kiện
.venv\Scripts\python -m app paths --branch "Malware & Reverse Engineering/Malware Analysis"      # một nhánh
.venv\Scripts\python -m app paths --force                            # ghi đè cả nhánh đã chỉnh tay
```

## Nạp lại và chỉnh tay

- `importPaths()` chạy trong `startup.prepare()`, tức mỗi lần start và mỗi lần Quét lại. File nào có `md_hash` khác lần trước thì nạp lại. Sửa file `.md` bằng editor rồi bấm Quét lại là web cập nhật.
- Admin thêm mũi tên trên web: `POST /api/admin/links` → `addArrow()`:
  - hai cuốn phải cùng nhánh;
  - từ chối nếu trùng, nếu tạo vòng lặp, hoặc cuốn đích đã đủ 3 mũi tên vào. Cách kiểm tra: chạy `dropCycles()` trên danh sách cũ + mũi tên mới, xem có mất mũi tên nào không;
  - xong thì `savePathMd()` ghi lại file với `by: ban`.
- Xoá: `DELETE /api/admin/links/{id}` → `dropArrow()`, cũng gọi `savePathMd()`.
- Hai endpoint trả về toàn bộ mũi tên của nhánh; `store.replaceBranchLinks()` thay vào state, rồi trang Quản trị và Roadmap tự vẽ lại.

## Vẽ sơ đồ: `pathGraph.js`

`pathGraph(books, links, opts)` trả về một `<div class="pg-scroll">` chứa SVG. Màn hình hẹp thì sơ đồ cuộn ngang trong khung, trang không bị tràn.

1. **Cột** (`layout()`): mỗi cấp độ là một làn (Cơ bản → Trung cấp → Chuyên sâu), làn không có sách thì bỏ. Trong một làn, cuốn đọc sau một cuốn **cùng cấp** dịch sang phải một cột. Thứ tự duyệt là thứ tự topo (`topoOrder()`), nên mũi tên luôn đi từ trái sang phải.
2. **Thứ tự trong cột**: xếp theo trung bình độ cao của các cuốn đứng trước (heuristic *barycenter*, giảm số mũi tên cắt nhau), rồi đến năm, rồi đến tên. Mỗi cột được căn giữa theo chiều dọc.
3. **Thẻ sách**: `<foreignObject>` chứa một `<button class="pg-card">` gồm cover, tên, năm (và "đã đọc" với admin). Dùng `button` nên đi được bằng phím Tab.
4. **Mũi tên**: đường cong Bézier bậc 3 từ cạnh phải thẻ A tới cạnh trái thẻ B: `M x1,y1 C x1+c,y1 x2-c,y2 x2,y2`, với `c` bằng nửa khoảng cách ngang. Đầu mũi tên là `<marker>`.
5. **Hiệu ứng chạy**: giống kỹ thuật trong artifact mẫu:
   ```css
   .pg-edge.flow { stroke-dasharray: 9 7; }
   @media (prefers-reduced-motion: no-preference) { .pg-edge.flow { animation: pg-flow 1s linear infinite; } }
   @keyframes pg-flow { to { stroke-dashoffset: -16; } }
   ```
   Dịch `stroke-dashoffset` đúng một chu kỳ nét đứt (9 + 7 = 16) nên vòng lặp liền mạch. Người dùng bật "giảm chuyển động" trong hệ điều hành thì mũi tên đứng yên.
6. **Rê chuột hoặc focus** vào một cuốn: `light(id)` tìm mọi cuốn đứng trước (`reach(id, up)`) và đứng sau (`reach(id, down)`). Các mũi tên trên chuỗi đó sáng lên, phần còn lại mờ đi (`.pg-svg.hovering`).
7. **Chế độ sửa** (`editable: true`, chỉ trang Quản trị): bấm thẻ gọi `onNode(id)`, bấm mũi tên (đường `pg-hit` rộng 16px, vô hình) gọi `onEdge(link)`.

Trang Roadmap → **Lộ trình học**: `branchPanel()` vẽ mỗi nhánh một khung. Header khung có nhãn "LLM đề xuất" hoặc "đã chỉnh tay". Cuốn chưa có cấp độ hiện thành chip ở dưới sơ đồ.

![Lộ trình học](images/man-hinh/13-roadmap-lo-trinh.png)

![Rê chuột lên một cuốn](images/man-hinh/13b-lo-trinh-hover.png)

## Trang Quản trị (`admin.js`, chỉ admin)

Trang có 3 thẻ (`ui.section`, nhớ trong `storage` khoá `adminSection`): **Công cụ** (thẻ công cụ + Nhật ký), **Quản lý sách** (`components/bookManager.js`) và **Không gian lộ trình**. Sau lần vẽ đầu, mỗi thay đổi trong store chỉ vẽ lại dòng số liệu và thẻ đang mở (`paintBooks()` / `paintWorkspace()`), giữ nguyên vị trí cuộn.

**Quản lý sách** (`bookManager.js`): bảng mọi cuốn, lọc phía trình duyệt trên `state.books` (tìm không dấu theo `haystack`, cấp độ, trạng thái, `meta_by`, `marks`, chưa có tóm tắt), 50 dòng mỗi lần. Mỗi dòng sửa cấp độ, trạng thái, đánh dấu bằng `PATCH /api/books/{id}` rồi `replaceBook()`. Ô tìm chỉ vẽ lại phần kết quả (`repaintResults()`) để không mất con trỏ khi gõ.

Nút **Quản trị** trên header có class `admin-only`, nên viewer không thấy. Nếu `state.page` còn nhớ `admin` từ phiên trước mà người đang đăng nhập không phải admin, `main.js` đưa về Thư viện. Server cũng chặn mọi endpoint `/api/admin/*` bằng `needAdmin`.

![Trang Quản trị](images/man-hinh/15-quan-tri-cong-cu.png)

| Thẻ | `kind` | Hàm chạy (`services/jobs.py`) |
|-----|--------|-------------------------------|
| Quét lại thư mục | `sync` | `prepare()` |
| Xử lý sách mới | `ingest` | `ingest.runIngest()` (trang 14) |
| Viết tóm tắt | `summarize` | `prepare()` rồi `summary.runSummary(limit, force, jobs)` |
| Tạo lộ trình học | `paths` | `paths.runPaths(fids, force)` |

Hàng "LLM" chọn Claude CLI, Codex CLI hoặc Gemini API, cùng số cuốn gọi song song; áp dụng cho mọi thẻ.

**Chạy nền**: `JobRunner` (gắn ở `app.state.jobs`):
- `start(kind, params)` chỉ cho **một** công cụ chạy một lúc; đang chạy mà bấm thêm thì trả lỗi 422 "Đang chạy …".
- Công cụ chạy trong một thread riêng, với **kết nối SQLite riêng** (`connect()`), vì kết nối của request đã đóng khi request trả về.
- Mỗi dòng tiến độ (`notify`) thêm giờ phía trước, lưu tối đa 500 dòng trong bộ nhớ.
- Trang gọi `GET /api/admin/jobs` mỗi 1,5 giây để cập nhật khung Nhật ký. Lúc đang chạy chỉ vẽ lại khung này, để không mất chữ đang gõ trong ô nhập.
- **Dừng** (`POST /api/admin/jobs/stop` → `JobRunner.stop()`):
  - đặt một `threading.Event` của job, trạng thái chuyển `running` → `stopping`;
  - handler nhận hàm `stop()` (`event.is_set`) và truyền xuống `runSummary(stop=…)`, `runPaths(stop=…)`, `runIngest(stop=…)`;
  - `runSummary`: mỗi cuốn kiểm tra `stop()` trước khi gọi LLM (`Stopped`); vòng `as_completed` huỷ các future chưa chạy, xử lý và **lưu** các cuốn đã gọi xong;
  - `runPaths`: kiểm tra trước mỗi nhánh;
  - cả hai ghi `result["stopped"] = USER_STOP` và một dòng vào log (`logs/slib.log`, `logs/spath.log`);
  - handler trả về thì trạng thái là `stopped`. `sync` không dừng được.
- Chạy xong (hoặc dừng xong): trang tải lại thư viện (`GET /api/library`) và số liệu (`GET /api/admin/overview`).

## Không gian lộ trình và lộ trình riêng

![Không gian lộ trình](images/man-hinh/16-quan-tri-chinh-lo-trinh.png)

**Lộ trình riêng** (custom path) là lộ trình admin tự dựng: có tên, sách lấy từ bất kỳ lĩnh vực nào, và mũi tên giữa các cuốn đó. Lộ trình theo nhánh vẫn là mặc định; hai loại tồn tại song song.

| Tầng | File | Vai trò |
|------|------|---------|
| Database (migrate_005) | `custom_paths` (`slug`, `title`, `note`, `md_hash`), `custom_path_books` (`path_id`, `book_id`, `sort`), `custom_path_links` (`path_id`, `from_id`, `to_id`, `note`) | Xoá sách thì xoá luôn dòng của nó (`ON DELETE CASCADE`) |
| Repository | `repositories/custom_paths.py` | SQL thuần |
| Service | `services/workspace.py` | Nghiệp vụ và file `.md` |
| API | `POST/PATCH/DELETE /api/admin/custom-paths[/{id}]`, `.../{id}/books`, `.../{id}/links` | Mỗi lệnh trả lại cả lộ trình; `GET /api/library` có `custom_paths` cho mọi tài khoản |
| Giao diện | `components/pathBoard.js` (bảng), `components/admin.js` (chọn lộ trình), `roadmap.js` → `customView()` | |

**File là nguồn dữ liệu**, giống tóm tắt: mỗi lộ trình riêng là `data/paths/custom/<slug>.md`, gồm front matter `title`, các phần `## Ghi chú`, `## Sách` (tên file bỏ đuôi) và `## Lộ trình` (`- A -> B: lý do`).
- Mỗi thay đổi trên app ghi lại file bằng `saveMd()`.
- `importAll()` chạy trong `prepare()` (lúc mở app và lúc Quét lại):
  - nạp file đã đổi (so `md_hash`);
  - quên lộ trình đã bị xoá file;
  - gọi `adoptLegacy()`: file `data/paths/_legacy/*.md` (lộ trình nhánh chỉnh tay mà `retaxonomy` để riêng) thành lộ trình riêng, rồi chuyển file gốc vào `_legacy/adopted/`.

**Luật của mũi tên** giống lộ trình nhánh. `workspace.addLink()` từ chối khi:
- một trong hai cuốn không thuộc lộ trình;
- đã có mũi tên đó;
- `dropCycles()` loại nó (vòng lặp, hoặc cuốn đích đã có `MAX_IN = 3` mũi tên vào).

`removeBook()` bỏ luôn các mũi tên nối với cuốn đó. `deletePath()` chuyển file vào `data/backup/deleted_paths/`.

**Bảng kéo thả `pathBoard(opts)`**:
- **Làn và cột** (migrate_006, migrate_008): mỗi cấp `co_ban`, `trung_cap`, `nang_cao` (và `""` chưa phân cấp, chỉ khi có cuốn chưa có cấp) là một làn có 1–6 **cột** đọc từ trái sang phải. Cột là bố cục **của từng lộ trình**, không phải thuộc tính của sách:
  - vị trí: lộ trình riêng dùng cột `custom_path_books.step`; lộ trình nhánh dùng bảng `branch_layout (field_id, book_id, step, sort)`. File ghi `- [cột N] Stem` (cột 1 không ghi; file cũ ghi `[bước N]` vẫn đọc được), trong `## Sách` của lộ trình riêng hoặc `## Bố cục` của lộ trình nhánh;
  - số cột của từng làn: `custom_paths.columns` / `path_branches.columns`, dạng `trung_cap=3,nang_cao=2` (làn không ghi = 1 cột), ghi ở front matter `columns:`. `paths.parseColumns()` / `columnsText()` đọc, ghi và giới hạn 1–6. `runPaths` (LLM viết lại nhánh) xoá cả vị trí lẫn số cột;
  - bảng vẽ `max(số cột đã đặt, cột lớn nhất đang dùng)` cột; **cột trống được giữ**. Ô **Cột** ở đầu làn gọi `onColumns(level, n)` → `admin.js` → `setColumns()`: giảm số cột thì dồn sách ở cột bị bỏ về cột cuối;
  - thả vào một cột gọi `onMove(id, level, cột, beforeId, false)`. Thả vào ô **+** cuối làn gọi `onMove(id, level, cột mới, null, true)`, làn có thêm một cột;
  - `admin.js` → `layoutAfterMove()` tính thứ tự, vị trí và số cột mới, rồi lưu bằng `PUT /api/admin/custom-paths/{id}/order` hoặc `PUT /api/admin/branches/{field_id}/layout` (`book_ids`, `steps`, `columns`);
  - `pathGraph(books, links, { steps })` ở trang Roadmap dùng đúng cột đó khi lộ trình đã được xếp tay (bỏ cột trống); chưa xếp thì vẫn tự xếp theo mũi tên.
- **Cột (cũ):** trước migrate_006 mỗi cấp chỉ có một cột. Thẻ **giữ đúng thứ tự được truyền vào**: lộ trình riêng theo `custom_path_books.sort`, lộ trình nhánh theo tên. Nối hay xoá mũi tên không làm thẻ đổi chỗ.
- **Mã viết tắt** `shortCodes()`: chữ cái đầu của các từ trong tên, bỏ từ nối (for, the, of…), tối đa 4 chữ, thêm số nếu trùng (LBH, BHB, PBA…). Mã hiện trên thẻ và trong danh sách mũi tên.
- **Danh sách mũi tên** dưới bảng: `MÃ tên → MÃ tên ×`. Nút × gọi `onEdge(link, { ask: false })`, xoá ngay không hỏi lại. Rê chuột lên một dòng thì mũi tên tương ứng sáng lên, và ngược lại (`light()`).
- **Kéo thẻ** (HTML5 drag & drop, kiểu dữ liệu `application/x-lib-book`). Khi kéo qua, `placeIn()` tìm thẻ đứng ngay sau chỗ thả, đánh dấu bằng vạch xanh (`drop-before` / `drop-after`, chỉ đổi `box-shadow` nên không xô lệch bố cục).
  - Lộ trình riêng: thả gọi `onMove(id, level, beforeId)`. `admin.js` tính thứ tự mới (`orderAfterMove()`), gửi `PUT /api/admin/custom-paths/{id}/order` (`workspace.reorder()`), và đổi cấp nếu thả sang cột khác.
  - Lộ trình nhánh: chỉ khi đổi cột mới gọi `onLevel(id, level)`. `admin.js` gửi `PATCH /api/books/{id}` với `level`. `update_book()` đặt `meta_by = 'ban'` và ghi lại file tóm tắt, nên **cấp mới là cấp của cuốn sách ở mọi nơi**. Nút ‹ / › làm việc tương tự cho người dùng bàn phím.
- **Nối mũi tên:** `pointerdown` trên `.pb-dot` bắt pointer, vẽ một đường tạm trong SVG theo con trỏ. `pointerup` dùng `elementFromPoint()` tìm thẻ đích rồi gọi `onLink(from, to)`. Bấm chấm mà không kéo thì vào chế độ chọn: bấm thẻ kế tiếp để nối, Esc để huỷ; Enter trên chấm cũng vậy.
- **Mũi tên:** một lớp SVG phủ trên các cột. `draw()` đọc toạ độ thẻ (`getBoundingClientRect`) rồi vẽ Bézier: sang phải, sang trái, hoặc vòng qua bên phải nếu hai cuốn cùng cột. Lớp này được vẽ lại khi bảng đổi kích thước (`ResizeObserver`). Bấm vào mũi tên gọi `onEdge(link)`.
- **Ô tìm sách** (chỉ lộ trình riêng): lọc `state.books` theo `haystack` (không dấu), tối đa 8 kết quả. Kéo kết quả vào cột (`application/x-lib-add`) hoặc bấm **+ Thêm** gọi `onAdd(id, level | null)`.

Với lộ trình theo nhánh, `admin.js` dùng chung bảng này nhưng gọi `POST/DELETE /api/admin/links` như trước, không có ô tìm sách và nút ×.

**Không nhảy trang:** sau lần vẽ đầu, mỗi thay đổi (cấp độ, mũi tên, lộ trình) chỉ vẽ lại phần số liệu và không gian lộ trình (`renderAdmin()` → `paintWorkspace()`). Hàm này giữ vị trí cuộn của trang, của bảng và của các danh sách. `keepFocus()` trả focus với `preventScroll`.

**Khung bên trái:** danh sách lộ trình riêng, ô tạo lộ trình mới, rồi danh sách nhánh nhóm theo lĩnh vực lớn, có ô lọc (`branchList()`). Mỗi nhánh ghi `số cuốn có cấp độ / tổng số cuốn`.

## Test

`tests/management/test_paths.py`:
- `dropCycles` bỏ vòng lặp và mũi tên vượt giới hạn;
- `branchMap` đúng nhánh cấp 2;
- `runPaths` với backend giả bỏ mũi tên vòng lặp và mã bịa;
- chỉnh tay chuyển nhánh sang `ban` và LLM bỏ qua nhánh đó trừ khi `force`;
- file `.md` sửa tay được nạp lại đúng một lần;
- viewer bị chặn 403 ở mọi `/api/admin/*`;
- `JobRunner` chạy xong và từ chối công cụ lạ.

`tests/management/test_stop.py`: dừng một job đang chạy (`running` → `stopping` → `stopped`); `sync` không dừng được; `runSummary` dừng sau cuốn đã gọi và giữ file của cuốn đó; `runPaths` dừng trước nhánh kế; viewer bị 403.
