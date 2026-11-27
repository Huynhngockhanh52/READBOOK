# Bước 6: Bước 4 của pipeline, tạo DOCX

File: `translate/core/md2docx.py`.

- `checkTpl`: kiểm tra template một lần trước khi chạy, phải có đủ style `Heading 1`, `KC H2-4`, `KC NORMAL`, `KC DEF`, `Command`.
- `makeDocx`: phân tích Markdown bằng mistune (AST) → mở template → xóa phần thân (giữ `sectPr`) → `DocWriter` thêm từng khối → lưu vào bộ nhớ, mở lại để kiểm tra → `writeAtomic`. Bản cũ chép template sang đích rồi sửa tại chỗ; lỗi giữa chừng thì phải xóa file hỏng.
- `DocWriter` gom các hàm `addRun/addInline/addPara/addList/addCode/addBlock` của bản cũ thành một lớp. Cách ánh xạ style giữ nguyên, kể cả block quote dùng style `KC DEF`.
- EPUB: sau bước 4, mục `translation` và `docx` trong `manifest.json` được cập nhật cho các chương đã có đủ bản dịch và DOCX. Bản cũ làm việc này ở cuối `pipeline_epub` và báo lỗi nếu thiếu chương nào.
- Bản cũ chạy một tiến trình con cho mỗi file; giờ gọi hàm trực tiếp.

## Kết quả

`word/document.xml` của 24 DOCX (12 PDF, 12 EPUB) giống từng byte với mốc đối chiếu.
