# 14. Sách mới: từ `BOOKS\adds` tới tóm tắt và lộ trình

File liên quan:
- `src/code/management/services/ingest.py`
- `src/code/management/services/summary.py` (`runSummary(stems=…)`)
- `src/code/management/services/paths.py` (`runPaths(fids=…)`)
- `src/code/app/cli.py` (`cmd_ingest`)
- `src/code/app/services/jobs.py` (`doIngest`)

![Luồng sách mới](images/so-do/08-sach-moi.svg)

## Cách dùng

1. Chép file PDF/EPUB vào `READBOOK\BOOKS\adds\`, tên gì cũng được.
2. Chạy một trong hai cách:
   - Trang **Quản trị** → thẻ **Xử lý sách mới** → nút **Xử lý N file**;
   - hoặc dòng lệnh trong folder READBOOK:
     ```
     .venv\Scripts\python -m app ingest              # đổi tên, chuyển, tóm tắt, nối lộ trình
     .venv\Scripts\python -m app ingest --jobs 3     # 3 cuốn gọi LLM song song
     .venv\Scripts\python -m app ingest --no-llm     # chỉ đổi tên + chuyển + quét, không gọi LLM
     ```

## Từng bước của `runIngest()`

### 1. Đặt tên: `guessName()` và `cleanTitle()`

Mục tiêu là tên chuẩn của thư viện: `Tên sách (Năm).pdf`.

| Nguồn | Tên sách | Năm |
|-------|----------|-----|
| PDF (`pdfMeta`) | `doc.metadata["title"]` | năm lớn nhất trong các dòng `©` / `Copyright` của 10 trang đầu (không quá năm sau) |
| EPUB (`epubMeta`) | `<dc:title>` trong file OPF | `<dc:date>` |
| Dự phòng | tên file | số `19xx` / `20xx` trong tên file |

Metadata rỗng, quá ngắn hoặc vô nghĩa ("Untitled", "Microsoft Word…") thì dùng tên file. `cleanTitle()` sau đó:
- bỏ rác hay gặp: `(z-lib.org)`, `libgen`, `[Retail]`, `(Packt)`, ISBN, `www…`;
- đổi `_` và dấu chấm giữa chữ thành dấu cách;
- tên dài hơn 60 ký tự thì bỏ phần phụ đề sau `:` hoặc ` - `;
- bỏ ký tự Windows không cho phép trong tên file.

Ví dụ: `Practical_Malware_Analysis_2012_(z-lib.org).pdf` → `Practical Malware Analysis (2012).pdf`.

### 2. Chuyển file: `moveAdds()`

- Thư viện đã có **đúng tên đó, cùng định dạng** → coi là trùng. File được chuyển sang `BOOKS\adds\_trung\` để bạn tự xem. Không file nào bị xoá.
- Cùng tên nhưng **khác định dạng** (đã có PDF, thêm EPUB) → chuyển vào `BOOKS` thành cặp PDF + EPUB của cùng một cuốn.
- Còn lại → chuyển vào `BOOKS` với tên mới.

### 3. Quét: `prepare()`

Như nút Quét lại: thêm vào database, tạo ảnh bìa, đọc mục lục và số trang, đoán lĩnh vực theo từ khoá.

### 4. Tóm tắt: `runSummary(stems=…)`

Chỉ gọi LLM cho **các cuốn vừa thêm** (`limit=0`, `stems=` danh sách tên mới), dùng prompt `src/instructions/book_summary.md` (trang 11). Kết quả cho mỗi cuốn:
- **lĩnh vực** (tối đa 5, chép đúng từ danh sách hợp lệ, lĩnh vực chính ghi đầu tiên);
- **cấp độ**: Cơ bản / Trung cấp / Chuyên sâu;
- **tag**;
- tóm tắt và "học được gì".

Tất cả được ghi vào `data/summaries/<tên>.md` rồi nạp vào database.

### 5. Lộ trình: `runPaths(fids=…)`

`branchMap()` tìm nhánh của từng cuốn mới (theo lĩnh vực chính vừa được LLM gán). Chỉ các nhánh đó được tạo lại lộ trình (trang 13). Nhánh bạn đã chỉnh tay (`by = ban`) được giữ nguyên.

## Khi có lỗi

- Bước 1–3 không cần LLM, nên sách luôn vào được thư viện.
- Hết quota ở bước 4 hoặc 5: `runSummary` / `runPaths` dừng và báo lý do. Sau đó chạy lại **Viết tóm tắt** (cuốn đã có tóm tắt được bỏ qua) và **Tạo lộ trình học**.
- Đặt tên sai: rename file trong `BOOKS` rồi Quét lại. Nếu cuốn đó đã có tóm tắt, rename luôn file `data/summaries/<tên>.md` cho khớp.

## Test

`tests/management/test_paths.py`:
- `test_new_books_are_renamed_and_duplicates_set_aside`: tên rác được làm sạch, file trùng nằm trong `_trung`, sách mới có trong database;
- `test_clean_title`.
