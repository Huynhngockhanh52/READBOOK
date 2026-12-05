# Giao diện mới của cả app — kế hoạch

> Cách chạy: Native (làm từng task trong phiên, TDD, sổ theo dõi `.superpowers/sdd/19_app_ui_plan/progress.md`), một reviewer mới đọc toàn bộ ở cuối. Không commit nếu chưa được bảo.

**Goal:** đưa bản mẫu v9 vào app thật: khung chung (thanh trên, ribbon, khung tiêu đề, thanh đáy), làm lại Library và Management, bọc lại các khu khác; thêm Phát hành, Mục lục duyệt được, Sửa cây lĩnh vực.

**Architecture:** `js/shell/` lo khu → vùng → nút (khai báo trong `modules.js`, trạng thái trong `router.js`); mỗi khu xuất `render(el, area)` và một bảng hành động cho nút con. Component dùng chung ở `js/parts/`. Hàm thuần tách file riêng, test bằng `node --test`. Phía máy chủ thêm 3 service + API admin, test bằng pytest.

**Tech Stack:** FastAPI, SQLite, Pydantic; ES modules không build (`h()` / `mount()` của `utils.js`); CSS thuần với token.

**Spec:** `guide/app/step/19_app_ui.md`. Bản mẫu: `.superpowers/brainstorm/678-1795769137/content/ribbon-toc-9.html`, nguồn `.superpowers/ui-mockup/` (`mk6_ribbon.js` ribbon + dock, `mk7_extra.js` Library + lộ trình + theo dõi, `mk8_pages.js` trang một cuốn + Pipeline/Terminology/Account, `mk4.html` Management, `css5–9.css`).

## Global Constraints

- Khu: Library, Management, Translate, Slide, Pipeline, Terminology, Account (tên tiếng Anh); nút và chữ khác tiếng Việt.
- Màu khu: Library `#1d6a86`/`#6cbad6`, Management `#dc3e42`/`#ff6b6e`, Translate `#8e4ec6`/`#b88ae6`, Slide `#d9622b`/`#f08a5d`, Pipeline `#3e63dd`/`#7b97f0`, Terminology `#12a594`/`#3fd0b8`, Account `#64748b`/`#9aa8ba` (sáng/tối).
- Lề trang `max(16px, calc(100vw / 12))`; body 15px; h1 32px.
- Quyền giữ như `shell/areas.js`: admin mọi khu; tài khoản lớp Translate + Slide chỉ đọc; viewer chỉ Library.
- File mới ≤ ~250 dòng; tách khi dài hơn.
- Không ghi đè dữ liệu `by: ban`; mọi ghi file dùng ghi nguyên tử; mọi thay đổi quản trị ghi nhật ký.
- Kiểm trình duyệt dùng dữ liệu nháp trong scratchpad, chặn POST /api/queue, xoá profile Edge sau khi chụp.

## Review Focus

1. Đổi khu / vùng liên tục và bấm nút con khi trang chưa tải xong: không vẽ chồng, không lỗi.
2. Tài khoản lớp / viewer: không thấy nút quản trị, không gọi API admin.
3. Áp dụng cây lĩnh vực khi một bước giữa chừng lỗi: không ghi dở (sao lưu + kiểm trước).
4. Mục lục: file sửa ngoài khi đang mở (409), sách không có bookmark, sách EPUB.
5. Không gian lộ trình sau khi chuyển vào trang mới vẫn kéo thả, tạo cột, thêm mũi tên như cũ.

---

### Task 1: Khai báo khu và trạng thái vùng (`js/shell/modules.js`, `js/shell/router.js`)
- `modules.js`: `MODULES` = [{key, label, color, home, groups:[{name, area|null, cmds:[{key,label,icon, small?, focus?, area?, dock?, mode?, view?, toggle?, pop?, nw?}]}]}] cho 7 khu đúng bản mẫu v9 (Library 2 nhóm; Management: Thống kê, Sách, Phân loại, Nội dung, Lộ trình, Theo dõi; …). `DESC` (ScreenTip). `modulesFor(user)` theo `areasFor`.
- `router.js` (thuần): `cmdInfo(key)`, `groupOfArea(mod, area)`, `areaOfCmd`, `homeArea(mod)`, `nextState(state, cmdKey) → {mod, area, focus, action}`, `legacyArea(oldArea, oldPage) → {mod, area}`.
- Test `tests/web/router.test.mjs`: nút con giữ vùng; đổi khu nhớ vùng cũ; dock/mode/view/pop không đổi vùng; tài khoản lớp không có Management; legacy `management/admin` → `admin/over`.

### Task 2: Khung trang (`index.html`, `css/base.css`, `css/shell.css`, `js/shell/{topbar,ribbon,spotlight,tip}.js`, `main.js`)
- `index.html`: thanh trên mới (brand, `#modtabs`, ô tìm, theme, user, fold) + `#ribbon`; mỗi khu một `<main data-mod>`; `#monitor-page`; `#dock`.
- `ribbon.js`: vẽ nhóm (nút to, cột nút nhỏ), vạch trượt dưới tab và dưới nhóm/nút, ScreenTip, thu gọn (Ctrl+F1, bấm đúp, peek), chấm "đang chạy".
- `spotlight.js`: cuộn + làm tối 1,8 giây; IntersectionObserver trả về mức nhóm.
- `main.js` chỉ còn: đăng nhập, tải thư viện, gọi `router` vẽ khu; mỗi khu đăng ký `{render(el, area), actions}` (`registerModule`).
- Kiểm: app mở được mọi khu (khu chưa làm thì vẽ trang cũ bên trong khung), không lỗi JS.

### Task 3: Khung tiêu đề và thẻ số liệu (`js/shell/hero.js`, `css/hero.css`, `js/parts/statChips.js`)
- `hero({icon|cover, title, lead, stats, actions}) → Element`; vệt viền chạy một lần khi `mod/area` đổi (`heroKey`); `statChip(n, label, icon, onClick?)`.

### Task 4: Thanh đáy và trang theo dõi (`js/shell/dock.js`, `js/shell/monitor.js`, `css/dock.css`)
- Dùng `qapi` của `queue.js` (đọc trạng thái, dừng, chạy tiếp, xoá lượt) + nhật ký lượt đang chạy + nhật ký công việc quản trị (`/api/admin/jobs`).
- Bảng: Làn AI / Làn nhanh; tab Nhật ký có lọc; kéo đổi cao, Ctrl+J, Mở rộng → vùng `monitor` của khu; ẩn ở Library, Account và trang monitor.
- Gỡ khung hàng đợi khỏi trang Xử lý của Translate / Slide / Pipeline / Terminology (thanh đáy thay thế).

### Task 5: Ô tìm toàn app (`js/shell/search.js`)
- Sách (bìa, lĩnh vực, năm) → mở cửa sổ sách; Lĩnh vực → Management › Sách đã lọc (viewer: Library đã lọc); Tag → lọc; Thuật ngữ (admin, `/api/terms/list?q=`) → Terminology › Thuật ngữ. Phím `/`, mũi tên, Enter, Esc.

### Task 6: Component dùng chung (`js/parts/fieldTree.js`, `js/parts/filterPop.js`, `js/parts/charts.js`, `css/parts.css`)
- `fieldTree({books, state, onPick})` (cây có số đếm, mở/đóng, chấm lộ trình) — thuần phần đếm `countTree(books, fields)` test được.
- `filterPop(anchor, libFilter, onChange)` (lĩnh vực + đánh dấu + cấp độ + trạng thái).
- `charts.js`: `hbars`, `columns`, `segbar`, `legend` (tooltip, chạy khi mở).
- Test `tests/web/parts.test.mjs`: `countTree`, `applyLibFilter`.

### Task 7: Library (`js/library/{index,shelf,filter,road}.js`)
- Vùng `lib`: hero + thanh lọc + lưới bìa / danh sách toàn màn hình (`shelf.js`; bấm → cửa sổ sách). Gỡ hàng tab lĩnh vực và toolbar cũ (bộ lọc chung thay thế).
- Vùng `road`: hero + thanh lọc + `roadmap.js` (bản đồ / theo nhánh / lộ trình riêng thành nút con) + làm nổi theo đánh dấu (truyền `hot/dim` vào `pathGraph`).

### Task 8: Tách Management (`js/admin/{index,tools,books,paths}.js`)
- Chuyển nguyên phần công cụ + console (`tools.js`), Quản lý sách (`books.js` từ `bookManager.js` + cột Chuyên đề + thanh chọn nhiều), Không gian lộ trình (`paths.js`, giữ `pathBoard` nguyên vẹn, thêm hàng Tạo lộ trình và Lộ trình riêng). Xoá `admin.js`.
- Kiểm: kéo thả, tạo cột, thêm/xoá mũi tên, đổi tên lộ trình riêng chạy như trước.

### Task 9: Tổng quan (`js/admin/overview.js`, `js/admin/stats.js`)
- `stats(books, tocStates)` thuần (test): định dạng, phát hành, mục lục, cấp độ, năm, lĩnh vực. Trang: 4 ô số, 3 biểu đồ, danh sách bên phải khi bấm thanh, Việc nên làm, Mở gần đây.

### Task 10: Phát hành (máy chủ + giao diện)
- Migration `books.pub`, `pub_info`; gợi ý từ `marker`; front matter `pub`, `pub_info` trong file tóm tắt; `BookUpdate.pub/pub_info`; `BookOut` trả về.
- pytest: gợi ý từ tên; PATCH ghi file và DB; đọc lại từ file; `by: ban` giữ.
- Giao diện: cột + lọc ở Quản lý sách, khối Phát hành trong cửa sổ sách, thanh chọn nhiều.

### Task 11: Mục lục duyệt được — máy chủ (`management/services/tocedit.py`, API)
- Đọc/ghi `data/management/toc/<stem>.md`, trạng thái `approved|draft|bad|new`, Tự sửa (gợi ý), Duyệt/Bỏ duyệt, hash 409.
- `approvedToc(settings, stem)` cho cửa sổ sách và Terminology (`makeSkeleton`, `chapterOf`).
- pytest: định dạng vào/ra, Packt phẳng → Tự sửa, 409, approve dùng thay bookmark.

### Task 12: Mục lục duyệt được — giao diện (`js/admin/toc.js`, `js/admin/tocOps.js`)
- `tocOps` thuần (test): parse/serialize, indent/outdent giới hạn 3 cấp, lên/xuống khối, gộp dòng dưới, đổi loại. Trang theo bản mẫu; cửa sổ sách hiện nhãn "Đã duyệt"/"Bookmark gốc" + link "Sửa mục lục".

### Task 13: Sửa cây lĩnh vực — máy chủ (`management/services/fieldedit.py`, API)
- `apply(con, settings, ops)`: kiểm hết rồi mới làm; sao lưu; DB; `taxonomy.txt`; file tóm tắt (swapFields); file lộ trình; `field_style.json`; nhật ký.
- pytest: thêm/đổi tên/chuyển/xoá có sách; quá 3 cấp → lỗi, không ghi gì; tên có `/`; file lộ trình đổi tên.

### Task 14: Sửa cây lĩnh vực — giao diện (`js/admin/fields.js`, `js/admin/fieldOps.js`)
- `fieldOps` thuần (test): áp thao tác lên cây trong bộ nhớ, kiểm độ sâu, danh sách thay đổi chờ, hoàn tác. Trang theo bản mẫu (kéo thả, hộp xoá có chọn nơi chuyển sách, khung chi tiết, khung thay đổi chờ).

### Task 15: Translate và Slide
- Danh sách: `fieldTree` + ô tìm + lọc tình trạng; trang một cuốn: `hero` có bìa + công tắc tab; Translate › Đọc: thanh đọc dính, công tắc lớn Tiếng Việt / Song ngữ, A− / A+.

### Task 16: Pipeline, Terminology, Account
- Tab cũ → vùng ribbon; đầu trang `hero`; nút con focus đúng vùng.

### Task 17: Kiểm toàn app + tài liệu
- Kiểm trình duyệt mọi khu × vùng (admin, lớp, viewer; sáng/tối); cập nhật `guide/app/step/19_app_ui.md` mục "Đã làm", `.claude/CLAUDE.md`; reviewer cuối.

### Sau đó (kế hoạch riêng): Terminology giai đoạn B thử 50 thuật ngữ — ước tính chi phí, hỏi trước khi chạy AI.
