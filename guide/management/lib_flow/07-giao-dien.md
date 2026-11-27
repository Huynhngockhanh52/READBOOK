# 7. Giao diện web (frontend)

![Vòng lặp event → state → render](images/so-do/05-giao-dien.svg)

Frontend là JavaScript thuần, chia thành ES module (`import` / `export`). Không có framework, không cần build step. Ý tưởng chính: **mọi thứ trên màn hình được render từ một object `state`**. Muốn đổi màn hình thì gọi `setState()`, rồi các component tự render lại.

Bố cục lấy cảm hứng từ một news feed (tab theo chuyên mục, header có stats và chip, danh sách card) và các trang HTML danh sách làm trước đó (dải số liệu, chip, card rõ ràng).

![Home, light mode](images/man-hinh/01-trang-chu.png)

## Các file và vai trò

| File | Vai trò | Hàm chính |
|------|---------|-----------|
| `index.html` | Khung trang: header (logo, `#tabs`, nút chuyển trang Thư viện / Roadmap / Quản trị, search, nút theme, nút rescan), `#library-page` (`#hero`, `#toolbar`, `#results`), `#roadmap-page`, `#admin-page`, `<dialog id="book">`, `#toast`. Có một đoạn script nhỏ áp theme đã lưu trước khi trang hiện ra để không bị nháy màn hình. | |
| `css/app.css` | Toàn bộ style. Màu khai báo bằng CSS variable (`--bg`, `--surface`, `--ink`…), có hai bộ: light và dark. | |
| `fonts/` | Font Be Vietnam Pro và JetBrains Mono (woff2) cùng `fonts.css`, đóng gói sẵn nên chạy offline. | |
| `js/main.js` | Entry point: nối component với store; xử lý search, theme, rescan, URL `#sach-12`; đo chiều cao header. | `wire()`, `load()`, `render()`, `syncHash()` |
| `js/store.js` | State của app, cùng mọi phép filter, sort, đếm; mũi tên lộ trình (`links`, `branchOf`, `branchBy`). | `setState()`, `setLibrary()`, `visibleBooks()`, `fieldCounts()`, `statsOf()`, `branchBooks()`, `branchLinks()`, `replaceBranchLinks()` |
| `js/fieldStyle.js` | Màu và mã ngắn (`SEC`, `AI`, `CRYPTO`, `NET`, `DEV`) cho từng lĩnh vực cấp 1. | `fieldStyle(topField)` |
| `js/api.js` | Gọi server; lỗi HTTP được đổi thành `Error` với message tiếng Việt. | `api.library()`, `api.updateBook()`, `api.openBook()`, `api.sync()`, `api.overview()`, `api.startJob()`, `api.addLink()`, `api.dropLink()` |
| `js/utils.js` | Helper dùng chung. | `h()`, `mount()`, `icon()`, `fold()`, `keepFocus()`, `toast()`, `storage` |
| `components/tabs.js` | Danh mục 2 hàng trên header: hàng nhóm (`[Group]` của taxonomy) và hàng lĩnh vực lớn của nhóm đang chọn, có số cuốn. | `renderTabs()` |
| `components/hero.js` | Header của trang: eyebrow/breadcrumb, tiêu đề, khung số liệu `statsPanel()` (số cuốn + thanh tỷ lệ có tóm tắt, thanh cấp độ, thanh tiến độ đọc; mỗi đoạn là nút lọc `level` / `status`). Ở tab *Tất cả* có các overview tile xếp theo nhóm, mỗi nhóm thu gọn được (`groupSection()`, nhớ trong `closedGroups`); ở các tab khác có chip lĩnh vực cấp 2 và cấp 3. Nút `foldButton()` ẩn số liệu và tile (nhớ trong `heroFolded`). | `renderHero()`, `foldButton()`, `groupSection()`, `statsPanel()`, `overviewTile()`, `chipRows()` |
| `components/toolbar.js` | Số kết quả, filter định dạng, status, quick filter, tag đang lọc, sort, chuyển list/grid. | `initToolbar()`, `renderToolbar()` |
| `components/results.js` | Danh sách: `card()` cho list view, `shelfItem()` cho grid view; `coverEl()` vẽ cover hoặc placeholder. | `renderResults()`, `coverEl()` |
| `components/bookManager.js` | Thẻ **Quản lý sách** của trang Quản trị: bảng mọi cuốn, bộ lọc (đánh dấu, nguồn, cấp độ, trạng thái, chưa có tóm tắt, tìm), sửa nhanh cấp độ / trạng thái / đánh dấu / nguồn trên từng dòng. `sourceSelect()` (ô chọn nguồn, PATCH `source`) dùng chung với `detail.js`. | `renderBookManager()`, `sourceSelect()` |
| `js/marks.js` | Năm dấu của admin (nhãn, màu, icon); `markBadges(book)` vẽ icon nhỏ trên thẻ (chỉ admin). Bộ lọc `state.mark` / `state.edited` nằm trong `store.js` → `matchesFilters()`, ô chọn ở `toolbar.js` (có số cuốn). | `MARKS`, `markBadges()` |
| `components/detail.js` | Book dialog (`<dialog>` có sẵn của HTML): read view (summary, gạch đầu dòng học được gì, thông tin sách, mục lục) và edit view; viewer không thấy nút mở file, status, note, sửa. | `renderDetail()`, `readView()`, `factsBlock()`, `tocBlock()`, `editView()`, `save()` |
| `components/fieldPicker.js` | Cây checkbox chọn tối đa 5 lĩnh vực. | `fieldPicker()` |
| `components/auth.js` | Màn hình Đăng nhập / Đăng ký (trang 10). | `showAuth()` |
| `components/roadmap.js` | Trang Roadmap: sơ đồ cây (trang 12) và lộ trình học, mỗi nhánh một khung (trang 13). | `renderRoadmap()`, `mapView()`, `pathView()`, `branchPanel()` |
| `components/tocTree.js` | Mục lục phân cấp Part → Chương → mục trong book dialog (trang 12). | `buildTree()`, `parseTitle()`, `tocTree()`, `tocCounts()` |
| `components/pathGraph.js` | Sơ đồ SVG một nhánh: làn cấp độ, thẻ sách, mũi tên Bézier chạy, sáng chuỗi khi rê chuột, chế độ sửa (trang 13). | `pathGraph()`, `layout()`, `topoOrder()` |
| `components/admin.js` | Trang Quản trị: thẻ công cụ, khung nhật ký (poll job), chỉnh mũi tên lộ trình (trang 13). | `renderAdmin()`, `start()`, `poll()`, `editor()`, `pickNode()`, `removeLink()` |

## `store.js` chi tiết

```js
export const state = {
  books, fields, maxFields,
  selectedField,            // lĩnh vực đang chọn (null = Tất cả)
  query, format, status,    // search, PDF/EPUB, trạng thái đọc
  quick, tag, sort,         // quick filter, tag đang lọc, cách sort
  view,                     // "list" | "grid"
  openBookId,               // cuốn đang mở trong dialog
};
```

| Hàm | Làm gì |
|-----|--------|
| `subscribe(fn)` / `setState(patch)` | Merge patch vào `state`, lưu `selectedField`, `sort`, `view` vào `localStorage`, rồi gọi mọi listener. |
| `setLibrary(data)` | Nhận response của `/api/library`. Dựng cây (`buildTree()`), rồi `decorate()` từng cuốn. |
| `decorate(book)` | Thêm vào mỗi cuốn: `fieldSet` (mọi lĩnh vực kể cả cấp cha), `formats`, `top` (lĩnh vực cấp 1 của lĩnh vực chính, quyết định màu card), `trail` (đường dẫn lĩnh vực chính), `haystack` (text đã bỏ dấu để search). |
| `fieldTrail(id)` / `topOf(id)` | Chuỗi lĩnh vực từ gốc tới `id`, và lĩnh vực cấp 1 của nó. |
| `visibleBooks()` | Filter theo mọi điều kiện (`matchesFilters()` + lĩnh vực), rồi sort theo `SORTS[state.sort]`. |
| `fieldCounts()` | Đếm số cuốn mỗi lĩnh vực theo các filter khác đang bật; đây là các con số trên tab và chip. |
| `statsOf(books)` | Các số trong dải stats: tổng, có summary, đang đọc, đã đọc, có PDF, có EPUB. |
| `sampleCovers(fieldId, n)` | Vài cover mới nhất của một lĩnh vực, dùng cho overview tile. |
| `replaceBook(book)` | Thay một cuốn bằng bản server vừa trả về sau khi save. |

### Search không cần dấu

`utils.fold()` chuẩn hoá chuỗi về dạng tách dấu (NFD), xoá dấu, và đổi "đ" thành "d". Cả `haystack` lẫn chữ bạn gõ đều đi qua hàm này, nên gõ `mat ma` vẫn ra "mật mã". Ô search có debounce 120ms để không filter lại sau mỗi phím.

![Search không dấu](images/man-hinh/07-tim-kiem-khong-dau.png)

## Một component điển hình

Mỗi component có hai hàm:
- `initX(root)`: chạy một lần để gắn event. Thường chỉ gắn **một** listener `click` cho cả vùng, rồi xem phần tử nào được bấm qua `data-...` (event delegation).
- `renderX(root)`: chạy mỗi khi `state` đổi; đọc `state` rồi dựng lại DOM.

DOM được tạo bằng `h(tag, props, ...children)`, không dùng `innerHTML`, nên tên sách có ký tự lạ cũng không phá được trang:

```js
h("button", { class: "chip", "data-field": id, "aria-pressed": String(active) }, label, h("span", { class: "chip-n" }, count))
```

- `mount(el, ...children)` thay toàn bộ nội dung và bỏ qua `null`.
- `keepFocus(root, fn)` nhớ phần tử đang được focus (qua `data-key`), render lại, rồi focus lại đúng chỗ, để người dùng bàn phím không bị mất vị trí.

## Màu theo lĩnh vực

`fieldStyle(book.top)` trả về `{ code, color }`. Màu được truyền vào CSS bằng biến `--accent` trên từng phần tử (`style="--accent:#e5484d"`). CSS chỉ cần viết một lần:

```css
.card::before { background: var(--accent); }     /* viền màu bên trái card */
.code         { color: var(--accent); }          /* mã SEC / AI / … */
```

Tab, overview tile, card, cover trong grid view, eyebrow của hero và dialog đều dùng chung cơ chế này. Muốn đổi màu một lĩnh vực, chỉ cần sửa `STYLES` trong `fieldStyle.js`.

## `main.js`: nối mọi thứ

1. `wire()`:
   - gọi các hàm `init…` (`initTabs`, `initHero`, `initToolbar`, `initResults`, `initDetail`);
   - `subscribe(render)`;
   - gắn event cho search, theme, rescan, phím `/`, nút Back.
2. `render(state, patch)`: render lại tabs, hero, toolbar, results, dialog. Nếu thay đổi **chỉ** là mở hoặc đóng một cuốn (`openBookId`) thì chỉ render dialog.
3. `load()`: `api.library()` rồi `setLibrary()`.
4. URL `#sach-174`: `syncHash()` ghi cuốn đang mở lên thanh địa chỉ. Back sẽ đóng dialog; bookmark URL sẽ mở lại đúng cuốn.
5. **Theme:** `currentTheme()` đọc `data-theme` trên `<html>` (hoặc theme của Windows); nút theme đảo giá trị rồi lưu vào `localStorage`.
6. **Sticky toolbar:** `ResizeObserver` đo chiều cao header, ghi vào biến CSS `--header-h`, để toolbar dính ngay dưới header ở mọi độ rộng cửa sổ.

## Book dialog (`detail.js`)

Dialog dùng thẻ `<dialog>` có sẵn của HTML với `showModal()`. Trình duyệt tự lo phím `Esc`, khoá focus trong dialog và lớp nền tối `::backdrop`. Mọi cách đóng (nút `×`, `Esc`, click ra nền tối) đều kết thúc ở event `close` → `setState({ openBookId: null })`.

- `readView(book)`:
  - **cột trái:** cover, nút **Mở PDF/EPUB**, status, đánh dấu, **Nguồn thông tin** (`sourceSelect()`), thông tin file;
  - **cột phải:** eyebrow, title, breadcrumb lĩnh vực (click để lọc), tag (click để lọc), "Sách nói về", "Đọc xong, bạn sẽ học được", note.
- `editView(book)`: `fieldPicker`, ô tag, hai ô summary; nút **Lưu thay đổi** gửi PATCH.
- `save(book, changes, message)`: `api.updateBook()` → `replaceBook()` → toast. Lỗi thì hiện toast đỏ với lý do server trả về.

![Book dialog](images/man-hinh/03-chi-tiet-sach.png)
![Edit view](images/man-hinh/05-sua-thong-tin.png)

## Light / dark và màn hình nhỏ

- `app.css` có bộ biến mặc định (light). Bộ biến dark áp dụng khi `<html data-theme="dark">`, hoặc khi Windows đang ở dark mode mà người dùng chưa chọn gì.
- `@media (max-width: 720px)`:
  - tab scroll ngang, card gọn hơn (ẩn tag và đường dẫn, năm nằm trên dòng meta);
  - overview còn 2 cột;
  - dialog full màn hình, chuyển thành một cột.

| | |
|---|---|
| ![Dark mode](images/man-hinh/04-nen-toi.png) | ![Mobile](images/man-hinh/09-man-hinh-dien-thoai.png) |
