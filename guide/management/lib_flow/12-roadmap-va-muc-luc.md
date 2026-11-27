# 12. Roadmap, mục lục và thông tin sách

File liên quan:
- `src/code/app/web/js/components/roadmap.js`
- `src/code/management/services/toc.py`
- `src/code/app/web/js/components/detail.js` (`factsBlock`, `tocBlock`, `learnBlock`)
- `src/code/app/web/js/components/tocTree.js` (mục lục phân cấp)

## Mục lục và số trang (`services/toc.py`)

- `readToc(path)` dùng PyMuPDF `doc.get_toc()` để lấy outline của PDF hoặc EPUB (tối đa 3 cấp, 400 dòng), kèm số trang.
- `fillToc()` chạy lúc start và mỗi lần Rescan, chỉ với các cuốn có `books.toc IS NULL`, tức chưa đọc lần nào.
  - Ưu tiên PDF vì số trang khớp sách in.
  - Số trang của EPUB tính theo bố cục mặc định nên chỉ là ước lượng (hiện "≈").
- Kết quả lưu dạng JSON `[[cấp, tiêu đề, trang], ...]`, hoặc `[]` khi sách không có outline (thường là bản scan). Hiện có 264/281 cuốn có mục lục.
- Thêm bản PDF/EPUB mới cho một cuốn thì `scanner` đặt lại `toc = NULL` để đọc lại.

`GET /api/library` **không** gửi mục lục, để giữ gói dữ liệu nhỏ. Khi mở một cuốn, `detail.js` gọi `GET /api/books/{id}` để lấy mục lục rồi lưu tạm trong `tocCache`.

## Cửa sổ chi tiết

Thứ tự ở cột phải:
1. eyebrow: mã lĩnh vực, cấp độ, nhãn;
2. tên sách, lĩnh vực, tag;
3. "Sách nói về";
4. "Đọc xong, bạn sẽ học được": `learnBlock()` biến các dòng `- ...` thành danh sách gạch đầu dòng. Dòng "Nên biết trước:" hiện mờ hơn;
5. **"Thông tin sách"** (`factsBlock()`): năm xuất bản, số trang, định dạng và dung lượng, cấp độ, ghi chú bản scan;
6. **"Mục lục"** (`tocBlock()` gọi `tocTree.js`, xem mục dưới). Tiêu đề ghi số phần và số chương, ví dụ "Mục lục (4 phần · 13 chương)";
7. note và nút "Sửa thông tin" (chỉ admin).

## Mục lục phân cấp (`components/tocTree.js`)

Outline của PDF/EPUB thường phẳng: "Part I" và "Chapter 1" có khi cùng cấp 1. `tocTree.js` dựng lại cây như sách in.

1. `buildTree(toc)` đọc `[[cấp, tiêu đề, trang], ...]` thành cây bằng một stack theo cấp.
2. `parseTitle()` nhận dạng tiêu đề bằng regex:
   - `PART_RE`: "Part I", "Part 2", "Phần 3", "Section one";
   - `CHAP_RE`: "Chapter 4", "Chương 5", "Ch. 6";
   - `NUM_RE`: "7. Tiêu đề", "8 Tiêu đề";
   - `APPX_RE`: "Appendix A", "Phụ lục B".

   Kết quả là `{kind: part | chapter | appendix | other, num, text}`.
3. Nếu outline phẳng, một node cấp 1 kiểu `part` theo sau là các node `chapter` cùng cấp thì các chương đó được **chuyển vào trong** Part. Node cấp 1 có ít nhất 2 con là chương cũng được coi là Part.
4. `tocTree(toc, expandAll)` vẽ:
   - Part: `section.toc-part` có dải `header.toc-part-h` ("Part I" + tên + trang);
   - chương: `li.toc-ch`. Chương có mục con dùng `<details>` (bấm để mở), có ô số thứ tự `.toc-num` và số mục `.toc-n`;
   - mục con cấp 3 thụt vào thêm một bậc, có đường kẻ chấm bên trái.
5. `tocCounts()` đếm số phần và số chương cho tiêu đề. Nút "Mở tất cả" đặt mọi `<details>` ở trạng thái mở.

![Mục lục phân cấp](images/man-hinh/03c-muc-luc-phan-cap.png)

Cách O'Reilly chia sách cũng là Part → Chapter (`part01.html`, `ch01.html`) và ghi cấp độ theo khoảng ("beginner to intermediate", "intermediate to advanced"). Thư viện dùng 3 mức Nhập môn / Trung cấp / Nâng cao cho đơn giản.

## Roadmap (`components/roadmap.js`)

Bấm **Roadmap** ở góc trên. Trang có 2 chế độ xem (`state.roadmapMode`).

### Sơ đồ (`mapView`)

Cây nằm ngang: lĩnh vực cấp 1 → cấp 2 → cấp 3 → các cover.
- Mỗi node hiện số cuốn. Với admin, node hiện "đã đọc/tổng".
- Node lá hiện tối đa 7 cover; còn nữa thì có nút "+N".
- Bấm tên node: sang trang Thư viện, lọc theo lĩnh vực đó. Bấm cover: mở chi tiết sách.
- Chọn một tab lĩnh vực ở trên thì sơ đồ chỉ vẽ nhánh đó; tab "Tất cả" vẽ cả thư viện.
- Đường nối vẽ bằng CSS: `.rm-tree ul::before`, `li::before`, `li::after`.

### Lộ trình học (`pathView`)

Mỗi nhánh cấp 2 là một sơ đồ: cột theo cấp độ, mũi tên chạy "đọc trước → đọc sau". Cách tạo mũi tên bằng LLM, cách vẽ và cách admin chỉnh: xem [trang 13](13-lo-trinh-va-quan-tri.md).

Mỗi cuốn chỉ xuất hiện một lần, ở nhánh của lĩnh vực chính (lĩnh vực đầu tiên). Cấp độ lấy từ bước tóm tắt bằng LLM (`books.level`); admin cũng sửa được trong "Sửa thông tin". Cuốn chưa tóm tắt nằm ở dòng "Chưa phân cấp", nên chạy `summarize` cho hết sách thì lộ trình mới đầy đủ.

Filter **Cấp độ** ở toolbar trang Thư viện (`state.level`) dùng cùng dữ liệu này.
