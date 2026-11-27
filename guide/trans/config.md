# Cấu hình

## `book.toml`: bảng chương của một cuốn

Mỗi cuốn dịch có file `data/<năm>/<Tên sách>/book.toml`, do `--init` (hoặc nút **+ Dịch sách mới** trên web) tạo với bảng chương gợi ý từ mục lục. File sửa tay được.

```toml
title = "Prompt Engineering for LLMs"
stem = "Prompt Engineering for LLMs (2025)"                 # tên file sách trong thư viện
source = "BOOKS/Prompt Engineering for LLMs (2025).pdf"     # tính từ READBOOK
kind = "pdf"                                                # pdf | epub

[options]            # lần chạy gần nhất trên web, để điền sẵn

[[chapters]]
key = "preface"
title = "Preface"
pages = [11, 14]

[[chapters]]
key = "01"
title = "Introduction to Prompt Engineering"
pages = [19, 31]
```

- **Thứ tự `[[chapters]]` là thứ tự chương.** Xoá khối của mục không cần dịch (copyright, mục lục, index, about…).
- **PDF:** `pages = [trang đầu, trang cuối]`, đánh số từ 1 theo trình đọc PDF (không phải số in trên trang), lấy cả hai đầu.
- **EPUB:** `spine = 6` hoặc `spine = [7, 8]` (ghép spine 7 và 8 thành một chương). Spine là danh sách tài liệu trong EPUB theo thứ tự đọc, đánh số từ 1, không phải số trang. Xem danh sách spine bằng `--init` trên cuốn đã có `book.toml`.
- **`key`** trở thành tên file: `trans/part/01.pdf` → `trans/text/01.txt` → `trans/md/01.md` → `trans/docx/<Tên sách>_01.docx`. Khoá `"01"` và `"_01"` cho cùng tên file.
- Đổi khoảng trang của chương đã tách thì phải chạy lại bước 1 với `--overwrite`.

### `--init`

```bash
python src/code/translate/pipeline.py -i "BOOKS/Sách (2025).pdf" --init
```

- **PDF:** đọc bookmark. Lấy các mục cấp 1; riêng mục `Part …` thì lấy các chương cấp 2 bên trong. Trang bắt đầu thường đúng. Trang kết thúc = trang bắt đầu của mục sau trừ 1, nên có thể dư vài trang trắng hoặc trang cuối chương. PDF không có bookmark thì `book.toml` không có chương nào: tự điền.
- **EPUB:** mỗi mục spine có tên trong mục lục là một chương; các mục sau nó chưa có tên được gộp vào.
- Cuốn đã có `book.toml`: lệnh chỉ in gợi ý (kèm danh sách spine của EPUB), không ghi đè.

## `config/env_split.py` (cũ)

Trước đây bảng chương nằm ở `pdf_splits` / `epub_splits`, thư mục kết quả do `classification` quyết định (`data/<NHÓM>/<Sách>/`). Nay file này **chỉ còn dùng cho công cụ chuyển dữ liệu cũ** từ `datas/` (`src/code/translate/migrate.py`): bảng chương của sách cũ được chép sang `book.toml`. `classification` không còn được đọc.

## `config/env.py`

Chỉ cần khi dịch bằng `-m gemini`:

```python
API_GEMINI_KEY = "..."
MODEL = "gemini-2.5-flash"
# MODEL_35 = "..."       # nếu có, được ưu tiên hơn MODEL
# MODEL_31_PRE = "..."   # nếu có, được ưu tiên cao nhất
# API_GEMINI_URL = "..." # endpoint riêng (tùy chọn)
```

## Prompt và template

- Prompt dịch gồm 2 file trong `src/instructions/`:
  - `en2vi_prompt.md`: tin nhắn đầu của mỗi chương (đủ quy tắc dịch) kèm phiên 1.
  - `en2vi_next.md`: mẫu ngắn cho phiên 2 trở đi trong cùng hội thoại.

  Nội dung cần dịch được chèn vào chỗ `{CONTENT}`; nếu file không có `{CONTENT}` thì nội dung được nối vào cuối. Văn bản gốc được đặt trong thẻ `<van_ban>…</van_ban>` để model phân biệt văn bản cần dịch với yêu cầu (sách về prompt có nhiều câu lệnh mẫu). Nếu model chép cả thẻ vào bản dịch, pipeline tự bỏ thẻ đi.
- Template Word: `src/assets/templates/sample.docx`. Template phải có các style: `Heading 1`, `KC H2`, `KC H3`, `KC H4`, `KC NORMAL`, `KC DEF`, `Command`. Bước 1 của phần slide đọc lại DOCX theo đúng các style này.
- Prompt slide trong `src/instructions/`: `summary_chapter.md` + `summary_next.md` (bước 2), `sum2slide.md` + `sum2slide_next.md` (bước 3). `sum2slide.md` có thêm chỗ `{LAYOUTS}`, nơi chèn nội dung file yaml của template.
- Template slide: cặp `<tên>.pptx` + `<tên>.yaml` trong `src/assets/templates/`, chọn bằng `-t`. Trong yaml, mục `layouts` liệt kê từng layout với `purpose`, `use_when` và `fields` (tên ô: mô tả · sức chứa `a×b`, tức khoảng a ký tự mỗi dòng, tối đa b dòng). Ô `TXT_FOOT` do code tự điền nên không khai báo.
