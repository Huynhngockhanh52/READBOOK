# 19. Giao diện mới của cả app: ribbon, khung tiêu đề, thanh theo dõi

Bản mẫu đã duyệt qua 9 vòng: `.superpowers/brainstorm/678-1795769137/content/ribbon-toc-9.html` (mở bằng trình duyệt; dữ liệu thật, chỉ đọc). Mã nguồn bản mẫu: `.superpowers/ui-mockup/` (git bỏ qua).

## Yêu cầu (lời anh/chị, tóm tắt)

- "Các chức năng để lung tung, không biết module ở đâu, chức năng ở đâu… Nên để phân cấp, sử dụng navigation, có thể ẩn hiển thị giống như ribbon của word, làm hiệu ứng."
- Mục lục từng cuốn: "có thêm trường để tôi chỉnh, tôi chấp thuận thì sau sẽ sử dụng mục lục đó. Nhớ phải có phân cấp", đặt trong Quản trị.
- Sách chưa xuất bản: "có thêm trường gì đó để quản lý sách chưa hoàn thiện mới chỉ là draft".
- Bố cục "col-1 của 12": lề mỗi bên 1/12, nội dung 10/12; padding nhỏ; chữ to, không loạn.
- Tên khu bằng tiếng Anh: Library, Management, Translate, Slide, Pipeline, Terminology, Account. Management màu đỏ, Slide màu cam.
- Mỗi khu giữ trang như trước, "chỉ khi click chức năng con thì mới trọng tâm, còn không thì theo vùng chức năng".
- Tiêu đề trang nổi bật; hiệu ứng chạy một vòng quanh viền khung tiêu đề; số liệu thành một hàng thẻ bên dưới.
- Hàng đợi và nhật ký nằm dưới cùng, cao hơn, có nút mở rộng thành trang riêng.
- Cây lĩnh vực: "tạo thêm, xoá, chỉnh sửa các lĩnh vực… một trang giống như chỉnh sửa cây lĩnh vực".
- Quản lý sách: lọc theo chuyên đề, dễ gắn tag; cửa sổ chi tiết sách như cũ, mở được từ tìm kiếm và từ thống kê.
- Library chỉ có hai chức năng chính: Xem và Lộ trình đọc; lưới bìa, danh sách, lọc là chức năng con. Lĩnh vực và đánh dấu gộp thành một bộ lọc.
- Lộ trình "vẫn như cũ" (mũi tên đọc trước); Không gian lộ trình giữ kéo thả, tạo cột như bản gốc.
- "Nhớ viết code có cấu trúc, phân bố bố cục code hợp lý, kế thừa, hạn chế viết nhiều nội dung trong một file."

## Mục đích

Một khung chung cho mọi khu: biết ngay mình đang ở đâu (tab khu → nhóm ribbon → trang), mọi trang cùng một kiểu đầu trang, việc chạy nền luôn theo dõi được ở đáy màn hình. Thêm ba việc quản trị còn thiếu: mục lục duyệt được, tình trạng phát hành, sửa cây lĩnh vực.

## Khung chung (shell)

- **Thanh trên:** logo, 7 tab khu (chấm màu khu, vạch gạch chân trượt), ô tìm (phím `/`), sáng/tối, người dùng, nút thu ribbon.
  - Viewer chỉ thấy Library; tài khoản lớp thấy Translate và Slide (chỉ đọc) — giữ quy tắc của `shell/areas.js`.
- **Ribbon:** mỗi khu một bộ nhóm; mỗi nhóm = một *vùng chức năng* (một trang). Nút to = chức năng chính, nút nhỏ xếp dọc = chức năng con.
  - Mở khu: hiện trang của vùng nhớ lần trước, nhóm của vùng đó sáng (nền nhạt + vạch dưới nhóm).
  - Bấm nút con: nút sáng, trang cuộn tới vùng đó và làm tối phần còn lại 1,8 giây (spotlight); cuộn ra khỏi vùng thì ribbon về mức nhóm.
  - Hiệu ứng nút: nhô lên khi rê chuột, lún khi bấm, ScreenTip sau 0,45 giây (khu › nhóm, tên, một câu mô tả).
  - Thu gọn: nút ^, Ctrl+F1, bấm đúp tên khu; khi thu gọn, bấm tên khu thì ribbon trượt xuống tạm.
  - Nhãn MỚI nhấp nháy 2 lần; nút Hàng đợi có chấm xanh khi có lượt chạy.
- **Khung tiêu đề (hero):** icon khu (hoặc bìa sách ở trang một cuốn), đường dẫn "Khu › Nhóm", tiêu đề, một câu mô tả, **hàng thẻ số liệu** (bấm được thì lọc nhanh), nút hành động bên phải. Mở vùng mới thì một vệt màu khu chạy đúng một vòng quanh viền rồi tắt; vẽ lại cùng vùng thì không chạy.
- **Thanh đáy (dock)**, mọi khu trừ Library và Account:
  - tab Hàng đợi (chấm "1 đang chạy", số chờ), tab Nhật ký (dòng log mới nhất), Tạm dừng / Chạy tiếp, Mở rộng, thu/mở (Ctrl+J), kéo mép trên đổi chiều cao (mặc định ~52% màn hình);
  - Hàng đợi là một bảng liền: Làn AI rồi Làn nhanh; lượt đang chạy có viền màu và thanh tiến độ sọc chạy; lượt chờ đánh số, Lên đầu, Bỏ;
  - Nhật ký: lọc Tất cả / Lượt đang chạy / Cảnh báo và lỗi, tự cuộn;
  - **Mở rộng** → trang "Hàng đợi và nhật ký" (vùng Theo dõi của khu): bảng hàng đợi rộng + nhật ký lớn có ô tìm; bấm một lượt thì lọc nhật ký theo loại việc; "Thu về thanh đáy" quay lại trang trước.
- **Bố cục:** lề `max(16px, 100vw/12)` mỗi bên; chữ thân 15px, tiêu đề trang 32px, thẻ 14px bo góc, padding thẻ 12–16px.
- **Màu khu:** Library `#1d6a86`, Management đỏ `#dc3e42`, Translate tím `#8e4ec6`, Slide cam `#d9622b`, Pipeline xanh `#3e63dd`, Terminology `#12a594`, Account xám `#64748b` (mỗi màu có bản tối).
- Tôn trọng "giảm chuyển động" của hệ điều hành: tắt mọi hiệu ứng.

## Từng khu

**Library** (ai cũng thấy)
- *Xem:* toàn màn hình, lưới bìa hoặc danh sách (nút nhỏ trên ribbon và công tắc trên thanh lọc). Một **bộ lọc chung**: cây lĩnh vực › nhánh, đánh dấu, cấp độ, trạng thái đọc; lọc đang dùng hiện thành thẻ có ×. Bấm sách mở cửa sổ chi tiết.
- *Lộ trình đọc:* như cũ — mỗi nhánh một khung (`components/pathGraph.js`): làn Cơ bản → Trung cấp → Chuyên sâu, mũi tên chạy "đọc trước", rê chuột sáng cả chuỗi. Bộ lọc chung làm nổi cuốn khớp đánh dấu, cuốn khác mờ. Các chế độ cũ của Roadmap (bản đồ lĩnh vực, lộ trình riêng) giữ, thành nút con.

**Management** (admin)
- *Thống kê › Tổng quan:* 4 ô số (sách + định dạng, tóm tắt và cấp độ, mục lục đã duyệt / nghi lỗi, phát hành), biểu đồ sách theo lĩnh vực (thanh ngang, bấm → danh sách bên phải → cửa sổ sách), năm xuất bản (cột), cấp độ, Việc nên làm, Mở gần đây.
- *Sách:* dải công cụ (Quét lại, Sách mới, Viết tóm tắt) + Quản lý sách: cột Chuyên đề (cây lĩnh vực, số sách, chấm lộ trình, tag hay dùng), lọc, sửa trên dòng như cũ (cấp độ, trạng thái, 5 đánh dấu), cột Phát hành, tick nhiều cuốn → thanh dưới: Gắn tag, Thêm lĩnh vực, Cấp độ, Phát hành.
- *Phân loại › Cây lĩnh vực:* thêm / đổi tên / xoá / lên xuống / kéo thả (trên-dưới = đổi chỗ, giữa = chuyển vào; chặn quá 3 cấp); xoá hỏi chuyển sách đi đâu; lĩnh vực gốc sửa nhóm, mã, màu; thay đổi gom lại → Hoàn tác / Bỏ hết / **Áp dụng** (sao lưu → `taxonomy.txt` → DB → file tóm tắt và file lộ trình → nhật ký).
- *Nội dung › Mục lục:* danh sách sách theo Nghi lỗi / Nháp / Đã duyệt / Chưa xem; cây mục lục sửa được (Tự sửa, ra/vào cấp, lên/xuống, thêm, gộp dòng dưới, xoá, loại dòng Chương / Mục / Phụ lục / Bỏ qua, sửa tên và trang); **Duyệt**. Chưa duyệt thì app vẫn dùng bookmark gốc.
- *Lộ trình:* 1 cột 3 hàng — Tạo lộ trình học (công cụ AI có sẵn) · **Không gian lộ trình giữ nguyên `components/pathBoard.js`** (kéo thả, tạo cột, mũi tên) · Lộ trình riêng.
- *Theo dõi:* Hàng đợi, Nhật ký chạy, Mở rộng.

**Translate / Slide**
- *Danh sách sách:* cột Chuyên đề + ô tìm + lọc tình trạng; mỗi cuốn có các thanh tiến độ như cũ.
- *Một cuốn:* khung tiêu đề có bìa, số liệu (chương, đã duyệt, …), nút về danh sách, công tắc lớn **Xem | Xử lý** (Translate: **Đọc | Xử lý**). Nội dung từng tab giữ như cũ.
- *Đọc (Translate):* thanh đọc dính trên cùng: ẩn/hiện chương, tên chương, công tắc lớn **Tiếng Việt | Song ngữ** (nền trượt), cỡ chữ A− / A+, PDF gốc.
- Hàng đợi không còn nằm trong trang Xử lý — nằm ở thanh đáy.

**Pipeline, Terminology, Account:** giữ chức năng; mỗi tab cũ thành một vùng trên ribbon, đầu trang là khung tiêu đề mới. Terminology: Ghi chép (Sổ tay) · Tra cứu (Thuật ngữ, Bản đồ) · Xử lý (Chạy bước 1–2, Nhật ký thay đổi) · Theo dõi. Account: Tài khoản lớp · Cấp chương.

**Cửa sổ chi tiết sách** (giữ `components/detail.js`): thêm khối **Phát hành**; mục lục hiện bản đã duyệt nếu có (nhãn "Đã duyệt" / "Bookmark gốc") và link "Sửa mục lục". Mở từ: ô tìm, thống kê, danh sách, lộ trình.

**Ô tìm toàn app:** gõ là thả xuống: Sách (bìa, lĩnh vực, năm; bấm → cửa sổ sách), Lĩnh vực (→ Quản lý sách đã lọc), Tag, Thuật ngữ (admin; → Terminology › Thuật ngữ).

## Phía máy chủ (thêm mới)

1. **Phát hành** — cột `books.pub` (`pub` | `draft` | `paper`) và `pub_info` (JSON: nguồn MEAP / Early Release / Early Access / Leanpub / Khác, đã có tới chương, ngày tải, ghi chú). Lần đầu gợi ý từ tên file: MEAP, "(chưa xong)" → draft; `_paper` → paper; `_non` → draft (chờ xác nhận). Ghi cả vào front matter của `data/summaries/<stem>.md` (nguồn sự thật như các trường khác). `PATCH /api/books/{id}` nhận `pub`, `pub_info`.
2. **Mục lục duyệt được** — `data/management/toc/<stem>.md`:
   ```markdown
   ---
   book_id: The Claude Code Operating Model (2026)
   status: draft            # draft | approved
   approved_at:
   ---
   - [bo_qua] Cover
   - [chuong] 1. Claude Code as an Agent Framework | 3
     - [muc] From Command-Line assistant to agent framework | 6
   - [phu_luc] Afterword | 290
   ```
   Thụt 2 dấu cách mỗi cấp (tối đa 3), `| trang` là trang in. Trạng thái của một cuốn: `approved`, `draft`, `bad` (bookmark trống / một cấp / có dòng chỉ là số), `new`. API admin: danh sách trạng thái; đọc (bookmark gốc + bản nháp); lưu nháp (kèm hash, 409 nếu file đổi); Tự sửa (gợi ý, không ghi); Duyệt / Bỏ duyệt. Dùng bản đã duyệt ở: cửa sổ sách, khung chương của Sổ tay thuật ngữ, chương của từng trang khi trích Index.
3. **Sửa cây lĩnh vực** — `POST /api/admin/fields/apply` nhận danh sách thao tác (add, rename, move, delete+chuyển sách, reorder, group/code/colour của lĩnh vực gốc). Kiểm hết rồi mới làm (tối đa 3 cấp, không `/`, không trùng tên anh em); sao lưu như `retaxonomy.backupAll`; ghi `taxonomy.txt`; sửa DB; viết lại phần lĩnh vực trong file tóm tắt các sách bị ảnh hưởng (`retaxonomy.swapFields`); đổi tên file lộ trình nhánh; ghi `data/management/history`. Mã và màu lĩnh vực gốc lưu ở `data/management/field_style.json` (app đọc, thiếu thì dùng bảng cố định hiện có).
4. Không thêm API thống kê: tính từ `/api/library` (đã có định dạng, năm, cấp độ, đánh dấu, lĩnh vực) + danh sách trạng thái mục lục.

## Cấu trúc code (web)

Mỗi file một việc, dùng lại component chung:
- `css/base.css` (token, màu khu, bố cục 1-10-1), `css/shell.css` (thanh trên, ribbon, tip), `css/hero.css`, `css/dock.css`, `css/parts.css` (thẻ, chip, bảng, cây chuyên đề, popover dùng chung); CSS từng khu giữ file riêng.
- `js/shell/`: `modules.js` (khai báo khu → nhóm → nút, quyền), `router.js` (khu + vùng, nhớ vùng từng khu), `topbar.js`, `ribbon.js`, `spotlight.js`, `hero.js`, `dock.js`, `monitor.js`, `search.js`.
- `js/parts/`: `fieldTree.js` (cây chuyên đề có số đếm, dùng ở Quản lý sách, Translate, Slide, bộ lọc Library), `filterPop.js`, `statChips.js`, `charts.js` (thanh ngang, cột, thanh chia đoạn), `tip.js`.
- Khu: `js/library/{index,shelf,filter,road}.js`; `js/admin/{index,overview,books,bulk,tools,fields,fieldOps,toc,tocOps,paths}.js` (tách `admin.js` 587 dòng); `translate/`, `slide/`, `pipeline/`, `terminology/`, `account/` chỉ đổi phần đầu trang và cách vào tab.
- Hàm thuần (không DOM) tách riêng để test bằng `node --test`: ribbon state, TOC parse/autofix, fieldOps (kiểm thao tác cây), thống kê, bộ lọc.

## Không làm

- Không đổi logic các trang có sẵn (Sổ tay, Bản đồ, Cấp chương, trình xem slide, chạy pipeline); chỉ bọc khung mới.
- Không viết lại Không gian lộ trình; chỉ đặt nó vào hàng giữa của trang Lộ trình.
- Không đổi hàng đợi phía máy chủ.

## Không được xảy ra

- Mất dữ liệu khi áp dụng cây lĩnh vực (luôn sao lưu trước; lỗi giữa chừng thì không ghi gì).
- Ghi đè mục lục / tóm tắt / lộ trình bạn đã sửa (`by: ban`).
- Viewer hoặc tài khoản lớp thấy nút quản trị.
- Trang trống khi API lỗi: luôn có dòng báo lỗi rõ.

## Kiểm thử

- pytest cho 3 phần máy chủ (phát hành, mục lục, cây lĩnh vực): trường hợp thường, file sửa ngoài (409), cây quá 3 cấp, xoá có sách, đổi tên có file lộ trình, `by: ban` không bị ghi đè.
- `node --test` cho hàm thuần của web.
- Kiểm trình duyệt (Edge headless, dữ liệu nháp trong scratchpad, chặn POST /api/queue) qua mọi khu × vùng, sáng / tối, không lỗi JS.

## Đã làm (27/11/2026)

Ledger từng task: `.superpowers/sdd/19_app_ui_plan/progress.md`. Khác với bản thiết kế ở trên:
- **Cấu trúc file thật** (mỗi file một việc):
  - `js/shell/`: `modules, router, app, topbar, ribbon, spotlight, hero, dock, queueView, monitor, search, icons` và `bookArea.js` (danh sách ↔ một cuốn ↔ vùng ribbon, dùng chung cho Translate và Slide).
  - `js/parts/`: `fieldTree, treeCount, popover, charts, drawer, listTree` (cột Chuyên đề của Translate/Slide), `bookHero` (đầu trang một cuốn: bìa, số liệu, nút quay lại, công tắc Đọc|Xử lý).
  - `js/admin/`: `index, shared, jobs, books, overview, stats, workspace` (Không gian lộ trình giữ nguyên code cũ), `toc, tocApi, tocOps`, `fields, fieldOps, fieldRows, fieldSide`.
  - `js/library/`: `index, filters, filterPop`. `components/pubBlock.js` (Phát hành).
  - CSS mới: `shell, hero, dock, parts, library, admin, fields`.
- **Phát hành** nằm trong database (`books.pub`, `books.pub_info`, migrate_011, gợi ý lần đầu từ marker), không nằm trong front matter của file tóm tắt: file tóm tắt do LLM viết lại, còn phát hành là dữ liệu của admin như đánh dấu.
- **Cây lĩnh vực:** máy chủ tách hai file, `services/fieldtree.py` (cây trong bộ nhớ, kiểm toàn bộ) và `services/fieldedit.py` (sao lưu rồi ghi). File lộ trình của nhánh bị xoá chuyển vào `data/paths/_legacy/` (giống retaxonomy). Mã và màu lĩnh vực gốc ở `data/management/field_style.json`, `/api/library` trả về `field_style`.
- **Terminology:** thêm `GET /api/terms/stats` cho số liệu ở đầu trang.
- **Không có nút tạm dừng chung** cho hàng đợi: API chỉ có dừng/tiếp từng làn.
- **Quản lý sách:** cột tick + thanh sửa nhiều cuốn (`components/bulkBar.js`, phần thuần `bulkOps.js`: gắn tag, thêm lĩnh vực trong giới hạn 5, cấp độ, phát hành) và bộ lọc Phát hành. Translate/Slide có thêm lọc Tình trạng (`parts/progress.js`).
- **Áp dụng cây lĩnh vực nguyên khối:** mọi file được ghi ra file tạm trước khi commit DB (`services/filestage.py`); lỗi trước commit thì không đổi gì; lỗi sau commit (file đang bị khoá) thì app báo "Database đã đổi nhưng … file chưa ghi được" kèm đường dẫn bản sao lưu.
- **Hàng đợi:** bảng hàng đợi cũ trong trang đã bỏ; thanh đáy là nơi duy nhất hiển thị. `queue.js` chỉ còn API, tên lượt chạy và báo lượt chạy xong.
- **Review cuối** (reviewer mới, model mạnh nhất): 6 lỗi quan trọng và 4 lỗi nâng hạng đã sửa, mỗi lỗi có test đỏ trước; 5 lỗi nhỏ để sau (xem ledger, dòng `minor (deferred)`).

Kiểm: pytest 519 passed; `node --test tests/web` 107/107; trình duyệt (bản sao trong scratchpad) đi hết 7 khu × 64 lệnh với admin, tài khoản lớp (Library, Translate, Slide) và tài khoản xem (chỉ Library), sáng và tối, không lỗi JS; các luồng: sửa + duyệt mục lục, phát hành, mở sách → Song ngữ → Xử lý ở Translate/Slide, thêm/đổi thứ tự/xoá có chuyển sách/áp dụng ở Cây lĩnh vực.

## Sau giao diện: thử giai đoạn B của Terminology trên 50 thuật ngữ

Đã chạy bước 1–2 cho 50 cuốn AI Agents (27/11): 33 cuốn có Index, 16.842 thuật ngữ, 39.538 lần xuất hiện. Bước tiếp theo theo `18_app_terminology.md` § File thuật ngữ: AI viết `terms/<key>.md` cho 50 thuật ngữ gặp nhiều nhất (bỏ mục rác như `|`, `example`), trang học hiển thị file đó. Ước tính chi phí trước khi chạy.
