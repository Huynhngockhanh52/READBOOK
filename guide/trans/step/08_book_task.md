# Bước 8: `book_task.py`, công cụ phụ, xóa `main/`

> Đã đổi ở [bước 10](10_optimize.md): bước 3 không còn file `.part` / `.state.json`.

## `src/code/book_task.py`

Còn 3 việc: dịch → chờ duyệt → slide (xem `guide/trans/usage.md` mục 4).

| Code cũ | Code mới |
|---|---|
| Gọi `pipeline_pdf/epub.py` bằng tiến trình con, dò chữ quota trong stdout | Gọi `pipeline.main([...], rerun=...)` trực tiếp, nhận mã thoát 0/1/75 |
| Hẹn Task Scheduler chạy lại (`schtasks`), file `.book_task_retry.cmd` | Bỏ. Hết quota thì in thông báo, người dùng tự chạy lại |
| File đánh dấu `.book_task_incomplete` / `.book_task_complete` | Bỏ. Trạng thái suy ra từ file thật; bước 3 đã có `.part` / `.state.json` |
| `-t pdf|epub` | Bỏ, tự nhận theo đuôi file |
| `--overwrite` cho cả cuốn | Bỏ; dùng `pipeline.py --step … --overwrite` để làm lại có chọn lọc |

- Slide vẫn chạy `slide/pipeline.py` bằng tiến trình con (code cũ, giai đoạn 2 sẽ làm lại). Output được in trực tiếp; nếu thất bại do hết quota thì in thông báo và thoát 75.
  > Đã đổi ở [bước 11](../../slide/step/11_slide.md): gọi thẳng `slide.pipeline.main()`.
- Đã thử bằng cách giả `runSlides`: không có `--non-check` thì dừng chờ duyệt; có `--non-check` thì chép 12 DOCX sang `done/` rồi gọi slide; `done/` đã có thì chuyển thẳng sang slide.

## Công cụ phụ: `translate/tools/`

- `docx2pdf.py`, `merge_pdf.py` được chuyển bằng `git mv`, đổi tên hàm sang camelCase (`collectJobs`, `viaWord`, `viaOffice`, `mergeFiles`…).
- Phần sắp xếp chương bị lặp ở hai file (`FRONT_MATTER`, `chapter_token/id/sort_key`) được tách thành `tools/chapter.py`.
- Đã thử: `merge_pdf` gộp 12 part của mốc đối chiếu thành 245 trang; thiếu `--front-matter` thì báo lỗi đúng. `docx2pdf.collectJobs` liệt kê đúng 12 file (chưa chạy chuyển đổi qua Word).

## Xóa `main/`

`git rm -r main` (code cũ vẫn còn ở nhánh `old`). Phần dịch cũ cộng `book_task` là khoảng 6.100 dòng; phần mới (utils + translate + book_task) khoảng 3.700 dòng.

## Sự cố khi thử

Lần chạy thử `pipeline.py --step 124 -v` trên dữ liệu thật, output bị cắt bởi `| head`. Bước 4 kịp tạo `docx/Prompt_Engineering_for_LLM_preface.docx` mới, vì `docx/` thật chỉ còn file `_03` (các file khác đã được chuyển sang `done/`).

- Đã xóa đúng file vừa tạo (21:03, không ghi đè file nào) và thư mục `logs/` của lần thử.
- Đã sửa `RunLog.line`: lỗi khi in ra màn hình không còn bị ghi thành lỗi của chương.
- Bài học: chỉ thử trên thư mục gốc tạm, như script đối chiếu.
