# Trang Pipeline: chạy trọn một cuốn

Đưa một cuốn sách từ thư viện tới slide bằng một lần bấm. Pipeline chạy lần lượt: dịch (bước 1–4), duyệt (chờ hay không), slide (bước 1–5), PDF. Thiết kế: [step/17_app_pipeline.md](step/17_app_pipeline.md). Chỉ tài khoản **admin** dùng được.

## 1. Chọn sách

1. Bấm **Pipeline** trên thanh chức năng.
2. Gõ tên sách vào ô tìm (gõ không dấu cũng được). Danh sách lấy từ thư viện Management.
3. Mỗi cuốn có nút theo các bản đang có, **PDF** hoặc **EPUB**:
   - Cuốn đã có thư mục dịch hiện nhãn "đã có bản dịch · x/y chương đã dịch", nút thành **Mở (PDF)** hoặc **Mở (EPUB)**.
   - Cuốn chưa có thư mục dịch: bấm nút thì app tạo thư mục `data/<năm>/<tên sách>/`, chia chương gợi ý từ mục lục, như "+ Dịch sách mới" của Translate.

**Sách mới chưa có trong thư viện:**
1. Bỏ file vào `BOOKS/adds/`.
2. Ở **Management → Quản trị**, chạy **Xử lý sách mới** (nút trên trang Pipeline dẫn sang đó).
3. Quay lại Pipeline.

Pipeline không tự chạy công cụ này, vì nó có tuỳ chọn riêng và có thể gọi AI.

## 2. Trang của một cuốn

| Mục | Làm gì |
|---|---|
| **1 Chia chương** | Bấm để xem danh sách chương (khoá, tên, trang hoặc spine). **Sửa ở Translate** mở thẻ Xử lý của cuốn đó; bấm **Chia chương** ở đó để sửa. Nên xem lại trước khi chạy: chia sai thì AI dịch phí công. |
| **2 Chương chạy** | **Tất cả**, hoặc **Chọn chương…** rồi tick. |
| **3 Tuỳ chọn** | **Dịch:** model; với sách PDF có thêm số cột và OCR (PDF ảnh). **Duyệt:** *Không chờ: làm slide từ DOCX* (mặc định), hoặc *Chờ tôi duyệt rồi mới làm slide*. **Slide:** model, template, **Xuất PDF** (mặc định bật). |
| **4 Chạy** | **Chạy cả cuốn**. App hỏi lại trước khi chạy (bước dịch và soạn slide gọi AI, có thể mất nhiều giờ). Nút bị khoá khi cuốn này đang có lượt trong hàng đợi. |

App nhớ các tuỳ chọn của từng cuốn (ghi vào `[options]` của `book.toml`, ghi chú tay được giữ). Lần sau mở lại, form điền sẵn.

## 3. Pipeline chạy thế nào

Một lượt **Pipeline** vào **làn AI** của hàng đợi chung, cùng hàng đợi với Translate và Slide. Log nằm ở khung hàng đợi ngay trên trang.

1. **Dịch:** bước 1–4 cho các chương đã chọn. Chương đã có file của bước nào thì bỏ qua bước đó.
2. **Duyệt:**
   - *Không chờ:* đi tiếp. Slide lấy bản đã duyệt (`done/`) nếu có, không thì bản DOCX (`docx/`). App **không** tự chép `docx/` sang `done/`; nút Duyệt vẫn là việc của bạn.
   - *Chờ tôi duyệt:* nếu còn chương chưa duyệt, Pipeline dừng. Trang hiện **"Chờ duyệt: N chương (…)"** kèm nút **Duyệt ở Translate**. Duyệt xong, bấm **Chạy cả cuốn** lại: phần dịch đã xong được bỏ qua, app làm slide.
3. **Slide:** bước 1–5, hoặc 1–4 nếu tắt Xuất PDF. Bước 5 dùng PowerPoint trên máy chạy thư viện, theo đúng các luật không đụng PowerPoint bạn đang mở.

Thêm:
- **Không làm lại gì đã có**, kể cả bản sửa tay. Muốn làm lại thì dùng thẻ Xử lý của Translate hay Slide (có ô Làm lại).
- **Hết quota:** làn AI dừng. Bấm **Chạy tiếp** ở khung hàng đợi khi quota hồi; Pipeline chạy lại từ đầu nhưng bỏ qua phần đã xong.
- **Lỗi** ở khâu nào thì dừng ở khâu đó, không sang khâu sau. Xem log, sửa rồi chạy lại.
- **Dừng:** nút Dừng ở khung hàng đợi tắt lượt (cả PowerPoint do bước 5 mở).

## 4. Tiến độ

- Dòng tóm tắt "Dịch 3/12 · Duyệt 0/12 · Slide 0/12 · PDF 0/12".
- Bảng theo chương, ✓ là đã có file: **Tách · Text · Dịch · DOCX · Duyệt · MD · Tóm tắt · Nội dung · PPTX · PDF**.
- Khi cuốn này đang có lượt trong hàng đợi, trang tự đọc lại 5 giây một lần; một lượt xong thì trang cũng cập nhật.

## 5. Dòng lệnh

Cùng việc đó chạy được không cần web:

```
.venv\Scripts\python src\code\pipeline\run.py -i "data/2026/<sách>" -m codex [-p 01,02] [-c 2] [--ocr]
    [--review skip|wait] [--slide-model codex] [-t base_red] [--no-pdf]
```

Mã thoát: 0 (xong hoặc đang chờ duyệt), 1 (lỗi), 75 (hết quota: chạy lại đúng lệnh).
