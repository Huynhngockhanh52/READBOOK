# 17. Chức năng Pipeline: chạy trọn một cuốn

Ngày: 2026-11-20. Trạng thái: **duyệt** — anh/chị giao cho Claude tự quyết ("Xây dựng nhé, không hỏi gì thêm, xây dựng bằng thinking của bạn đề xuất").

## Yêu cầu (lời anh/chị)

- Thiết kế 12 (ngày 2026-11-14): "Sẽ có một chức năng là pipeline, cho tùy biến tất cả từ lúc thêm cuốn sách vào, chạy dịch, tạo slide."
- Đợt này: "Xây dựng pipeline cho tôi nhé", rồi "chức năng pipeline ấy". Với ba hướng đề xuất (A chạy trọn một cuốn, B bảng tiến độ cả thư viện, C cả hai), anh/chị trả lời: "Xây dựng nhé, không hỏi gì thêm, xây dựng bằng thinking của bạn đề xuất".

## Mục đích

Một trang để đưa một cuốn sách từ thư viện tới slide: chọn sách, xem lại chia chương, đặt mọi tuỳ chọn ở một chỗ (dịch, duyệt, slide, PDF), bấm **một lần**. App chạy nối các khâu qua hàng đợi chung và cho thấy cuốn đó đang tới đâu. Đây là bản web của lệnh `book_task.py` đang có.

## Cách làm đã chọn (*quyết định của Claude*)

| Hướng | Là gì | Vì sao chọn / không chọn |
|---|---|---|
| **A (chọn)** | Chạy trọn một cuốn, mọi tuỳ chọn ở một chỗ | Đúng ý "tùy biến tất cả từ lúc thêm sách tới tạo slide" |
| B | Bảng tiến độ cả thư viện, mỗi khâu một nút | Không chạy nối được. Trang danh sách của Translate và Slide đã cho thấy một phần tiến độ |
| C | Cả hai | Việc gấp đôi. B có thể thêm sau |

## Mục tiêu

1. Thẻ **Pipeline** (đang hiện "Sắp có") thành trang thật, chỉ admin dùng.
2. **Chọn sách:**
   - tìm trong thư viện Management (gõ không dấu cũng được);
   - mỗi cuốn có nút **PDF** / **EPUB** theo các bản đang có;
   - cuốn đã có thư mục dịch thì ghi "đã có bản dịch";
   - chọn một cuốn chưa có thư mục dịch thì app tạo luôn (như "+ Dịch sách mới" của Translate), kèm chia chương gợi ý từ mục lục.
3. **Một trang cho cuốn đã chọn:**
   - **Chia chương:** số chương, danh sách thu gọn (khoá, tên, trang hay spine), nút **Sửa ở Translate**. Nút này mở thẻ Xử lý của cuốn đó với bảng chia chương mở sẵn. Không làm thêm bảng chia chương thứ hai.
   - **Chương chạy:** tất cả, hoặc tick chọn.
   - **Dịch:** model, số cột và OCR (chỉ sách PDF).
   - **Duyệt:**
     - (•) *Không chờ: làm slide từ DOCX*. Đây là mặc định, theo lựa chọn của anh/chị ngày 2026-11-18: "kiểm tra sơ thấy ổn thì tạo slide luôn".
     - ( ) *Chờ tôi duyệt rồi mới làm slide*.
   - **Slide:** model, template, ô **Xuất PDF** (mặc định bật).
   - Nút **Chạy cả cuốn**. Bị khoá khi cuốn đó đang có lượt chờ hay đang chạy.
4. **Tiến độ:**
   - bảng theo chương: Tách · Text · Dịch · DOCX · Duyệt · MD · Tóm tắt · Nội dung · PPTX · PDF;
   - dòng tóm tắt "Dịch 3/12 · Duyệt 0/12 · Slide 0/12 · PDF 0/12";
   - khung hàng đợi chung, có log;
   - trang tự cập nhật khi lượt của cuốn đó đang chạy, và khi một lượt xong.
5. **Đang chờ duyệt** (đã chọn "Chờ tôi duyệt" và đủ DOCX): trang báo "Chờ duyệt: N chương", có nút **Duyệt ở Translate**. Duyệt xong, bấm **Chạy cả cuốn** lại: phần dịch đã xong được bỏ qua, app làm slide.
6. Có tài liệu `guide/pipeline/pipeline.md`.

## Không làm

- Chạy nhiều cuốn một lượt, hẹn giờ, bảng tiến độ cả thư viện (hướng B).
- Bảng chia chương thứ hai: dùng của Translate.
- **Nhập sách mới vào thư viện ngay trong Pipeline.** Công cụ "Xử lý sách mới" ở Quản trị có thể gọi AI và có tuỳ chọn riêng. Pipeline chỉ có một dòng dẫn sang Management → Quản trị.
- Làm lại (overwrite) từ Pipeline. Pipeline chỉ làm phần còn thiếu; muốn làm lại thì dùng thẻ Xử lý của Translate hay Slide.
- Tài khoản lớp: không thấy Pipeline (đã như vậy ở `shell/areas.js`).

## Không được xảy ra

- Gọi AI khi anh/chị chưa bấm **Chạy cả cuốn**.
- Ghi đè bản đã có, nhất là bản sửa tay. Pipeline không bao giờ truyền `--overwrite`.
- Tự chép `docx/` sang `done/`. **Duyệt** vẫn là việc của anh/chị; "không chờ" chỉ có nghĩa là slide lấy bản DOCX, như thẻ Slide đã làm.
- Hai lượt chạy cùng lúc trên một cuốn. Hàng đợi chung đã chặn việc này.
- Đụng vào PowerPoint anh/chị đang mở. Bước 5 dùng đúng các luật của `slide/pdf.py`.

## Cách chạy

### Một lượt mới trong hàng đợi: kind `"pipeline"`

```
{kind: "pipeline", year, title, steps: "all", keys: [...] (rỗng = cả cuốn), model: <model dịch>,
 options: {columns?, ocr?, review: "skip" | "wait", slide_model, template, pdf: bool}}
```

- **Làn:** luôn là `ai`, vì lượt có bước dịch.
- **Kiểm tra ngay lúc xếp hàng:** model, khoá chương, tuỳ chọn, template; sai thì trả 422.
- **Lệnh chạy:** `src/code/pipeline/run.py`.
- **Dừng:** như các lượt khác. Nếu lượt có xuất PDF thì tắt PowerPoint do bước 5 mở, như lượt Slide.
- **Nhớ tuỳ chọn cho lần sau:** tuỳ chọn dịch (`model`, `columns`, `ocr`), slide (`slide_model`, `slide_template`) và của Pipeline (`pipeline_review`, `pipeline_pdf`) được ghi vào `[options]` qua `writeOptions`. Ghi chú tay được giữ.

### `pipeline/run.py`: ba giai đoạn, trong cùng một process

1. **Dịch:** `translate/pipeline.py` các bước `1234` cho các chương đã chọn. Phần đã có thì tự bỏ qua.
2. **Duyệt:**
   - `review = "wait"` mà còn chương chưa có bản trong `done/`: in `[CHỜ DUYỆT] …` kèm danh sách chương, rồi kết thúc với mã 0.
   - `review = "skip"`: đi tiếp.
3. **Slide:** `slide/pipeline.py` các bước `12345` (bỏ `5` khi tắt Xuất PDF). Slide lấy `done/` nếu có, không thì `docx/`.

Mã thoát giữ đúng luật của hàng đợi:
- `0`: xong, hoặc đang chờ duyệt;
- `1`: lỗi, dừng ngay, không sang giai đoạn sau;
- `75`: hết quota. Làn dừng; bấm **Chạy tiếp** là chạy lại đúng lệnh, phần đã xong được bỏ qua.

Log có dòng mở đầu mỗi giai đoạn, ví dụ `== 1/3 Dịch (bước 1-4) ==`.

### Trang Pipeline (`js/pipeline/`, `css/pipeline.css`)

```
Pipeline · chạy trọn một cuốn
 [Tìm sách trong thư viện…]                       Sách mới: Management → Quản trị → Xử lý sách mới
 ┌ bìa  Large Language Models - The Hard Parts (2026)   đã có bản dịch          [PDF]
 └ bìa  Hands-On RAG for Production (2025)              Dịch 1/13 · Slide 1/13   [EPUB]

 ‹ Chọn sách khác      Large Language Models - The Hard Parts · PDF · 12 chương
 1 Chia chương  12 chương (gợi ý từ mục lục) ▸                      [Sửa ở Translate]
 2 Chương       (•) Tất cả  ( ) Chọn…
 3 Dịch         model [codex]   số cột [1]   [ ] OCR
   Duyệt        (•) Không chờ: làm slide từ DOCX   ( ) Chờ tôi duyệt rồi mới làm slide
   Slide        model [codex]   template [base_red]   [x] Xuất PDF
   [Chạy cả cuốn]
 Tiến độ  Dịch 3/12 · Duyệt 0/12 · Slide 0/12 · PDF 0/12
   Chương | Tách | Text | Dịch | DOCX | Duyệt | MD | Tóm tắt | Nội dung | PPTX | PDF
 Hàng đợi (khung chung, có log)
```

- **Tiến độ:** đọc từ hai API đang có, `GET /api/translate/books/{y}/{t}` và `GET /api/slide/books/{y}/{t}`. Không thêm API.
- **Tự cập nhật:** đọc lại 5 giây một lần khi hàng đợi có lượt của cuốn này đang chờ hay đang chạy, và mỗi khi một lượt xong.
- **Tuỳ chọn mặc định:** lấy từ `[options]` đã nhớ của cuốn sách. Không có thì: model `codex`, Duyệt "không chờ", Xuất PDF bật, template mặc định của Slide.

## Kiểm thử

- `tests/pipeline/`:
  - kiểm tra tham số khi dựng lệnh;
  - thứ tự ba giai đoạn (dịch và slide được thay bằng bản giả);
  - "chờ duyệt" dừng ở mã 0 với danh sách chương; "không chờ" đi tiếp;
  - 75 và 1 được truyền ra ngoài;
  - tắt PDF thì chỉ chạy bước 1234 của slide;
  - không bao giờ có `--overwrite`.
- `tests/app/test_queue_api.py`: lượt `pipeline` được nhận, vào làn `ai`, nhớ tuỳ chọn; tham số sai trả 422.
- `tests/web/`: hàm thuần tính bảng và dòng tóm tắt tiến độ; tên lượt "Pipeline · …" trong khung hàng đợi.
- **Trình duyệt** (Edge headless, dữ liệu tạm, xoá profile sau khi chạy):
  - tìm sách, chọn sách, form có giá trị mặc định;
  - bấm **Chạy cả cuốn**: yêu cầu gửi lên được **chặn lại** (CDP Fetch), kiểm tra nội dung, không chạy AI thật;
  - bảng tiến độ đúng với dữ liệu tạm;
  - không có lỗi JavaScript.

## Để builder quyết

Câu chữ, bố cục chi tiết, CSS (dùng token của `app.css`, nền sáng và tối), cách vẽ bảng tiến độ.

## Đã làm

Làm ngày 2026-11-20 theo [17_app_pipeline_plan.md](17_app_pipeline_plan.md).

Code:
- `src/code/pipeline/`: `command.py`, `run.py`, `service.py`;
- kind `pipeline` trong `app/services/runs.py` và `RunIn`;
- `js/pipeline/status.js`, `js/pipeline/index.js`, `css/pipeline.css`.

Test: `tests/pipeline/` (dựng lệnh, ba giai đoạn với dịch và slide giả), `tests/app/test_queue_api.py` (lượt pipeline, nhớ tuỳ chọn, tắt PowerPoint khi dừng), `tests/web/pipeline.test.mjs`, `tests/web/queue.test.mjs`.

Kiểm tra trên Edge headless bằng dữ liệu tạm (thư viện tạm quét từ bản chép của hai sách và một PDF nhỏ), 10 bước đều đạt:
- tìm và chọn sách, giá trị mặc định;
- bảng tiến độ;
- yêu cầu "Chạy cả cuốn" bị chặn ở trình duyệt và kiểm tra nội dung (không có lượt AI thật nào được gửi);
- dòng "Chờ duyệt";
- cuốn chưa có thư mục dịch thì được tạo khi chọn;
- nền tối; không có lỗi JavaScript.

Những chỗ khác bản thiết kế (*quyết định của Claude*):
- "Sửa ở Translate" mở thẻ Xử lý của cuốn đó; bấm "Chia chương" ở đó để sửa (bảng chia chương không tự mở).
- "Chạy cả cuốn" hỏi lại trước khi chạy, vì lượt gọi AI trong nhiều giờ.
- Dòng phụ của khung hàng đợi ghi "chung cho Translate, Slide và Pipeline".

Sửa sau buổi xem lại cuối (393 test Python, 64 test web đạt):
- Nút "Chạy cả cuốn" bị khoá khi ở chế độ "Chọn chương…" mà không còn chương nào được tick (kể cả khi chương đã tick bị chia lại ở Translate). Trước đây trường hợp này có thể chạy nhầm cả cuốn. Nút cũng khoá cho tới khi đọc được hàng đợi lần đầu, và khi cuốn chưa có chương nào.
- Nếu mọi chương chọn đã tách xong thì bỏ qua bước 1; trang báo khi không thấy file sách gốc.
- Sách EPUB không nhận số cột và OCR. Template sai bị báo ngay, trước khi dịch.
- Lượt dừng lại để chờ duyệt hiện "Chờ duyệt" (không phải "Xong") trong "Đã xong gần đây". Dòng hàng đợi ghi cả model dịch và model slide.
- Trang đọc hàng đợi 5 giây một lần; chỉ đọc lại file của cuốn khi có lượt đang chạy. Đổi sách giữa chừng không để lại bộ đếm cũ.
- Sách đã có thư mục chỉ có một nút "Mở (…)". Nút tạo bị khoá trong lúc tạo.
