# 13. Thẻ Đọc song ngữ (Anh – Việt)

Ngày: 2026-11-14. Trạng thái: **thiết kế, chờ duyệt**. Chưa có code nào được sửa.

## Yêu cầu (lời anh/chị)

- "Nếu translate này khi đọc có bản tiếng anh nữa thì đẹp, cho tôi thêm chế độ song ngữ nhe."
- Chọn cách A (hai cột, khớp ở heading), "nhưng có chế độ song ngữ hoặc tiếng việt nhé".

## Mục đích

Khi học trên thẻ **Đọc**, xem câu gốc tiếng Anh ngay cạnh câu dịch: đối chiếu thuật ngữ, kiểm tra chỗ dịch chưa rõ.
Không phải sửa bản dịch hay dịch lại.

## Hiện trạng

- Thẻ Đọc lấy bản Việt theo thứ tự `done/` → `docx/` → `md/` (bản thô). API `/chapters/{key}` đã trả kèm `original`
  = `trans/text/<key>.txt`.
- Nút "Bản gốc" hiện `original` dạng chữ thô trong khung `<pre>` cuộn riêng → khó đối chiếu.
- `text/<key>.txt` là **markdown tiếng Anh** (heading, đậm, code, hình), có rác từ EPUB: mã `idx_5f30448e` dính vào chữ
  (chương 2 *Context Engineering* có 84 mã), chữ đậm bị cắt kiểu `**O****rchestrator**`.
- Bản dịch **không khớp 1-1** với bản gốc: số đoạn khác (chương 2: ~214 EN / ~234 VI); heading bị chỉnh cấp, gộp
  ("# 3" + tiêu đề → "# Chương 3. …"), bỏ bớt ("Figure 1-1 …", "Tip"). *RAG Cookbook* chương 1: 50 heading EN / 39 VI.

## Thiết kế

### Hai chế độ

Nút chuyển trên thanh của thẻ Đọc: **Tiếng Việt** | **Song ngữ**. Mặc định Tiếng Việt (như hiện nay). Trình duyệt nhớ
lựa chọn (`storage "readerMode"`). Thay nút "Bản gốc" và khung `<pre>` cũ.

### Song ngữ trên màn hình rộng: các hàng khớp nhau ở heading

```
┌ Mục lục ┐┌ Tiếng Việt ─────────────────┬ English ───────────────────┐
│ 01      ││ ## 1.2 Lựa chọn IDE…        │ ## 1.2 Choosing Your IDE…  │  hàng 1
│ 02  ◀   ││ đoạn… đoạn…                 │ para… para… para…          │
│ …       ││ ### Vấn đề                  │ ### Problem                │  hàng 2
│         ││ đoạn…                       │ para…                      │
```

- Hai bên được cắt thành **đoạn mục** tại các heading đã ghép đôi. Mỗi cặp đoạn mục nằm cùng một hàng, nên heading hai
  bên luôn ngang nhau. Trong một mục có thể lệch vài dòng; bên ngắn hơn để trống phần dưới.
- Cả trang cuộn chung (không có khung cuộn riêng).
- Bản Anh hiển thị bằng cùng bộ markdown của bản Việt (cùng kiểu chữ), màu chữ nhạt hơn một chút để mắt ưu tiên bản Việt.
- *Quyết định của Claude:* dùng hàng khớp heading thay cho "cuộn theo tỷ lệ giữa hai heading" đã mô tả lúc chọn
  cách A — đơn giản hơn, heading luôn ngang nhau, không cần code đồng bộ cuộn. Giá: có khoảng trống ở bên ngắn hơn.

### Song ngữ trên màn hình hẹp (điện thoại)

Mỗi đoạn mục tiếng Việt có nút nhỏ **English** ở cuối; bấm thì mở bản Anh của mục đó ngay bên dưới (cách C).

### Ghép heading (JS thuần, `js/translate/bilingual.js`)

Mỗi heading có: chữ, cấp, vị trí tương đối trong chương (0–1, theo số ký tự). Điểm ghép một heading VI với một heading EN:

- **số mục** trùng (`1.2`, `2-1`, `A.3`, số chương) → cộng mạnh; cả hai có số mà khác nhau → không ghép;
- **chữ Latin chung** (bản dịch giữ thuật ngữ: *Context library*, *Pinecone index*, *Orchestrator*);
- **từ điển nhỏ** cho heading hay gặp: Problem/Vấn đề, Solution/Giải pháp, Discussion/Thảo luận, See Also/Xem thêm,
  Summary/Tóm tắt, Questions/Câu hỏi, References/Tài liệu tham khảo, Further reading/Đọc thêm, Chapter/Chương,
  Introduction/Giới thiệu, Conclusion/Kết luận, Appendix/Phụ lục, Exercises/Bài tập, Preface/Lời nói đầu;
- **vị trí** gần nhau.

Quy hoạch động giữ thứ tự (không ghép chéo), được bỏ heading ở cả hai bên; cặp điểm thấp không dùng. Heading không ghép
được thì nằm trong đoạn mục hiện tại.

### Bản Anh

- Nguồn: `trans/text/<key>.txt`. Server làm sạch trước khi trả (`original`): bỏ mã `idx_xxxxxxxx`, nối `****` giữa hai
  chữ. Không sửa file trên đĩa.
- Chưa có bản gốc (chưa chạy bước 2): chế độ Song ngữ ghi "Chưa có bản gốc (bước 2)" và hiện bản Việt như thường.

## Không làm

- Ghép theo từng đoạn văn; sửa bước 3 để đánh dấu đoạn; dịch lại.
- Hình: bản thô `md/` và bản Anh trỏ tới hình nằm trong EPUB/PDF nên hiện chưa hiện được (giống bản Việt hiện nay).
  Lấy hình từ file sách gốc là việc riêng, làm sau nếu cần.
- Chế độ chỉ tiếng Anh.

## Kiểm thử

- Node test cho ghép heading và cắt đoạn mục: chương có "# 3" bị gộp, chuỗi Problem/Solution/Discussion lặp lại,
  heading "Figure …" chỉ có bên EN, không có heading nào.
- Pytest cho làm sạch bản Anh (`idx_…`, `****`), và API trả `original` đã làm sạch.
- Chạy thử trên 3 cuốn đang dịch, đếm số cặp ghép mỗi chương, xem bằng trình duyệt.

## Bổ sung trong lúc làm (2026-11-16, theo yêu cầu thêm)

- "Cho một button cho phép ẩn hiện sidebar, đồng thời làm mượt lại nội dung, các button hiện tại chưa có hiệu ứng làm
  mượt tốt" → nút ẩn/hiện mục lục chương (co/giãn có chuyển động, nhớ lựa chọn); đổi chương tại chỗ (trang cũ mờ khi
  tải, không nháy, giữ header và vị trí cuộn của mục lục); thanh trượt cho Tiếng Việt | Song ngữ, đổi chế độ không tải
  lại; chuyển màu mượt và hiệu ứng nhấn cho nút/tab/thẻ toàn app (`prefers-reduced-motion` vẫn tắt hết).
- "Nhìn hiện tại hơi khó nhìn… làm sao giao diện dễ đọc, dễ tìm hiểu hơn" → heading tiếng Anh cùng cấp với heading
  Việt; đường kẻ trước mỗi phần lớn; mục lục gọn (số chương một lần, A/B cho phụ lục, 2 dòng); bỏ `idx_…` cả ở bản
  dịch; DOCX có code nhiều dòng trong đoạn thường giờ thành khối code (`slide/docx2md.py`, `READ_VERSION = 2` để làm
  lại `trans/read/`).
