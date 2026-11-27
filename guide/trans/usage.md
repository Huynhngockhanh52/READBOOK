# Hướng dẫn sử dụng

Mọi lệnh chạy từ thư mục gốc `READBOOK/`.

## 1. Quy trình cho một cuốn sách mới

Sách lấy thẳng từ thư viện `BOOKS/`. Mỗi cuốn dịch có một thư mục `data/<năm>/<Tên sách>/` (năm là số trong `(YYYY)` của tên file; không có năm thì vào `data/unknown/`). Cách làm trên web: [translate.md](translate.md).

1. Tạo thư mục sách và `book.toml` với bảng chương gợi ý từ mục lục:
   ```bash
   python src/code/translate/pipeline.py -i "BOOKS/Prompt Engineering for LLMs (2025).pdf" --init
   ```
   Lệnh in ra bảng chương và đường dẫn `data/2025/Prompt Engineering for LLMs/book.toml`. Mở file đó, xoá các mục không cần dịch (bìa, mục lục, index…), sửa khoảng trang nếu cần. Cú pháp: [config.md](config.md).
2. Tách chương và trích text trước. Hai bước này chạy trên máy, không tốn quota:
   ```bash
   python src/code/translate/pipeline.py -i "data/2025/Prompt Engineering for LLMs" --step 12
   ```
   Mở `trans/text/` xem text có đúng không. Nếu PDF có 2 cột, thêm `-c 2` rồi chạy lại với `--overwrite`. Nếu là PDF scan (trang ảnh, không có chữ), xem mục 3 phần OCR.
3. Dịch và tạo DOCX:
   ```bash
   python src/code/translate/pipeline.py -i "data/2025/Prompt Engineering for LLMs" --step 34
   ```
4. Duyệt DOCX trong `trans/docx/`, đặt bản hoàn chỉnh vào `trans/done/`, rồi tạo slide (mục 5), hoặc để `book_task.py` lo cả quy trình (mục 4).

**Thư mục của một cuốn:**

```
data/2025/Prompt Engineering for LLMs/
  book.toml                        tên, file nguồn, bảng chương
  trans/part/01.pdf                1 tách chương (EPUB: 01.xhtml, kèm trans/manifest.json)
  trans/text/01.txt                2 trích text
  trans/md/01.md                   3 bản dịch thô
  trans/docx/<Tên sách>_01.docx    4 DOCX
  trans/done/<Tên sách>_01.docx    bản đã duyệt (đầu vào của slide)
  trans/read/01.md (+ img/)        bản cho thẻ Đọc trên web (tạo từ done/, không có thì docx/)
  slide/md/  slide/sum/  slide/section/  slide/pptx/
```

## 2. Lệnh pipeline

```bash
python src/code/translate/pipeline.py -i <sách> [tùy chọn]
```

| Tham số | Ý nghĩa |
|---|---|
| `-i` | Thư mục sách `data/<năm>/<tên>`, file `book.toml`, hoặc file sách `.pdf` / `.epub` trong `BOOKS/` (bắt buộc) |
| `-s`, `--step` | Các bước cần chạy, mặc định `1234`. Ví dụ `12`, `34`, `4` |
| `-p`, `--part` | Chỉ chạy một số chương, ví dụ `01,03` (khoá chương trong `book.toml`) |
| `-m`, `--model` | `codex` (mặc định), `claude`, `gemini`, `non-codex`, `non-claude` |
| `--overwrite` | Làm lại chương đã xong, **chỉ ở các bước có trong `--step`** |
| `-v` | In bảng trạng thái từng chương trước khi chạy, tiến độ từng phiên dịch và từng trang OCR |
| `--init` | Tạo `data/<năm>/<tên>/book.toml` với bảng chương gợi ý từ mục lục. Đã có thì chỉ in gợi ý, không ghi đè. Không chạy pipeline |

Tùy chọn thêm:

| Tham số | Mặc định | Ý nghĩa |
|---|---|---|
| `--limit` | 120000 | Số ký tự tối đa của một khối text (bước 2) và một phiên dịch (bước 3) |
| `-c`, `--columns` | 1 | Số cột chữ trong trang PDF |
| `--ocr` | tắt | PDF scan: trích chữ bằng OCR ở bước 2 (cài thêm, xem mục 3) |
| `--timeout` | 1800 | Số giây tối đa cho một lần gọi model |
| `--max-requests` | 5 | Gemini: mở chat mới sau số lần gửi này |
| `--delay` | 0 | Gemini: số giây chờ trước mỗi lần gửi |
| `--prompt` | `src/instructions/en2vi_prompt.md` | Prompt dịch (tin nhắn đầu mỗi chương) |
| `--template` | `src/assets/templates/sample.docx` | Template Word |

### Ví dụ

| Mục đích | Lệnh (sau `pipeline.py -i "data/2025/X"`) |
|---|---|
| Chạy đủ 4 bước | *(không thêm gì)* |
| Kiểm tra text trước khi dịch | `--step 12` |
| Xem chương nào đã xong ở từng bước | `--step 4 -v` |
| Sửa template rồi tạo lại toàn bộ DOCX | `--step 4 --overwrite` |
| Dịch lại chương 03 và tạo lại DOCX của nó | `--step 34 --part 03 --overwrite` |
| Dịch bằng Claude | `--step 3 -m claude` |
| PDF scan | `--step 2 --ocr` |

## 3. Quy tắc chạy

- **Bỏ qua phần đã xong.** Chương đã có file đầu ra ở bước nào thì bỏ qua bước đó (kể cả khi file đầu vào đã bị xóa).
- **Chạy theo từng bước.** Pipeline cho tất cả chương qua bước 1, rồi qua bước 2, v.v.
- **Kiểm tra đầu vào trước.** Ví dụ chạy `--step 34` mà chương 05 chưa có text thì dừng ngay, chưa gọi AI.
- **Lỗi ở một chương** chỉ ghi lại, các chương khác chạy tiếp. Cuối cùng in danh sách chương lỗi.
- **Đầu vào mới hơn đầu ra** (ví dụ vừa trích lại text nhưng bản dịch còn cũ): pipeline chỉ ghi `đã có (03.txt mới hơn)`, không tự làm lại. Muốn làm lại thì dùng `--overwrite`.
- **Mã thoát:** `0` xong, `1` có lỗi, `75` hết quota, `130` dừng bằng Ctrl+C.

### Bước 3: dịch

Mỗi chương được chia thành các phiên, mỗi phiên tối đa `--limit` ký tự (thường 1–4 phiên), và dịch trong **một hội thoại riêng**:

- Tin nhắn đầu: prompt `en2vi_prompt.md` kèm phiên 1.
- Phiên 2 trở đi: mẫu ngắn `en2vi_next.md` kèm nội dung, model vẫn nhớ quy tắc từ tin đầu.
- `non-codex` / `non-claude` không giữ hội thoại nên lần nào cũng gửi kèm prompt đầy đủ.

**Dịch đủ mọi phiên mới ghi file `trans/md/03.md`.** Lỗi, hết quota hay Ctrl+C giữa chừng thì chương đó chưa có file, và lần chạy sau dịch lại cả chương từ phiên 1. Chạy `--overwrite` mà dịch lại thất bại thì bản dịch cũ được giữ nguyên.

- AI chạy trong thư mục tạm ngoài project (`%TEMP%\readbook_llm`), để Claude/Codex không tự đọc `CLAUDE.md` của project.
- Tỉ lệ độ dài VI/EN dưới 0.7 thì log ghi `⚠ thiếu?`. Nên mở chương đó ra kiểm tra.

### PDF scan: OCR

PDF scan không có lớp chữ. Khi đó bước 2 báo `không có chữ, có thể là PDF ảnh` (hoặc `rất ít chữ` nếu chỉ một phần là ảnh). Cách xử lý:

```bash
python -m pip install -r requirements-ocr.txt      # cài một lần
python src/code/translate/pipeline.py -i "data/2025/X" --step 2 --ocr -v
```

- Dùng RapidOCR (`rapidocr_onnxruntime`). Model có sẵn trong gói pip, chạy bằng CPU, không cần cài Tesseract. Cần Python ≤ 3.12.
- Đo trên một chương mẫu: khoảng 6 giây/trang, đúng khoảng 97% ký tự. Lỗi hay gặp là dính 2 từ do mất dấu cách (`foryourusers`); bước dịch thường tự sửa được.
- OCR không nhận ra heading hay chữ đậm, bảng chỉ thành các dòng chữ, code có thể mất thụt lề.
- PDF 2 cột: thêm `-c 2`.

### Khi hết quota

```
[HẾT QUOTA] codex: "You've hit your usage limit … resets at 17:30"
  Đã xong  : 01, 02, 03
  Chưa xong: 04, 05, 06, 07
  Chạy lại khi quota hồi:
  python src/code/translate/pipeline.py -i "data/2025/X" --step 34
```

Trước khi dừng, bước 4 vẫn tạo DOCX cho các chương đã dịch xong. Khi quota hồi, chạy lại đúng lệnh được in ra.

## 4. Chạy cả cuốn: `book_task.py`

```bash
python src/code/book_task.py -i "data/2025/X" [-m <model>] [--non-check]
```

1. `trans/done/` đã có DOCX: chạy slide cho các chương đó (nếu chưa đủ PPTX) rồi kết thúc.
2. Chưa có: chạy pipeline đủ 4 bước. Hết quota thì in thông báo và thoát.
3. Đủ DOCX:
   - Mặc định: dừng để bạn duyệt và sửa DOCX, đặt bản hoàn chỉnh vào `done/`, rồi chạy lại đúng lệnh.
   - `--non-check`: tự chép `docx/` sang `done/` và chạy slide ngay.

Bước slide gọi thẳng pipeline slide (mục 5) với `--part` là các chương có DOCX trong `done/`, template mặc định `base_red`.

## 5. Tạo slide: `slide/pipeline.py`

Hướng dẫn đầy đủ (chuẩn bị DOCX, chọn template, sửa nội dung slide, lỗi thường gặp): [slide.md](../slide/slide.md).

```bash
python src/code/slide/pipeline.py -i "data/2025/X" [--step 1234] [-t base_red|base_blue]
```

| Bước | Đầu vào → đầu ra | Gọi AI |
|---|---|---|
| 1 DOCX → MD | `trans/done/X_01.docx` → `slide/md/01.md` + `slide/md/img/01.1.jpg` … | không |
| 2 tóm tắt | `slide/md/01.md` → `slide/sum/01.md` | có (`summary_chapter.md`) |
| 3 nội dung slide | `slide/sum/01.md` → `slide/section/01.md` | có (`sum2slide.md` + mô tả layout) |
| 4 PowerPoint | `slide/section/01.md` → `slide/pptx/X_01.pptx` | không |

- Tham số giống pipeline dịch: `-s`, `-p`, `-m`, `--overwrite`, `-v`, `--limit`, `--timeout`, `--max-requests`, `--delay`. Riêng `-t`, `--template`: tên template, mặc định `base_red`.
- **Template** là cặp file cùng tên trong `src/assets/templates/`: `<tên>.pptx` (khung slide, sửa trong Master View) và `<tên>.yaml` (danh sách layout, các ô và sức chứa, gửi cho AI ở bước 3). Hiện có `base_red` (đỏ – vàng, 13,3 × 7,5 inch) và `base_blue` (xanh lục, 10 × 5,6 inch). Muốn thêm template, chép thêm một cặp `.pptx` + `.yaml` vào thư mục này. Chi tiết: `src/assets/templates/base_red.md`.
- Trước khi chạy bước 3 hoặc 4, pipeline kiểm tra mọi tên layout và tên ô trong yaml có trong file `.pptx`. Lỡ đổi tên một ô trong Master View thì báo lỗi ngay.
- **Đổi template:** sức chứa mỗi ô khác nhau giữa các template, nên nên chạy lại cả bước 3 và 4: `--step 34 --overwrite -t base_blue`. Chỉ chạy lại bước 4 thì vẫn được, nhưng chữ có thể tràn khung.
- Chương trong `trans/done/` phải đúng tên `<Tên sách>_<khoá>.docx` (ví dụ `X_01.docx`). File không khớp chương nào được ghi vào log và bỏ qua. Nếu chỉ một phần chương đã có trong `done/`, giới hạn bằng `--part`.
- Bước 2 và 3 giống bước dịch: mỗi chương một hội thoại. Chương dài hơn `--limit` thì chia theo đoạn và gửi trong cùng hội thoại (`summary_next.md`, `sum2slide_next.md`). Lỗi hay hết quota giữa chừng thì chưa ghi file, lần sau làm lại cả chương.
- Bước 3 kiểm tra kết quả của AI trước khi ghi: layout và ô phải có trong template, slide nào cũng có `**Script:**`. Sai thì chương đó báo lỗi và không ghi file.
- Bước 4: ảnh co vừa khung (không cắt), ô không dùng bị xóa, chân trang `TXT_FOOT` tự điền "tên sách · tên chương" lấy từ slide đầu, Script thành ghi chú người nói. Không tìm thấy ảnh thì bỏ ô ảnh và log ghi `thiếu N hình`.

## 6. Log

Mỗi lần chạy, mỗi bước ghi nối thêm vào `logs/s<bước>.log` (phần slide: `logs/slide<bước>.log`):

```
================================================================
Step3. Prompt_Engineering_for_LLM | 2026-11-12 14:05 | codex
  [02] đã có
  [03] xong | 2 phiên | VI/EN 1.06 | 6m12s
  [04] dừng ở phiên 2/3: hết quota, lần sau dịch lại cả chương
  [05] chưa dịch (hết quota)
  Hết quota: You've hit your usage limit … resets at 17:30
  Tổng: 1 xong, 1 bỏ qua, 1 dừng, 1 chưa | 9m40s | mã thoát 75
```

Có thể xóa log bất cứ lúc nào; pipeline chỉ dựa vào file có trong `data/` để biết chương nào đã xong.

## 7. Công cụ phụ

```bash
# DOCX trong done/ → PDF (mặc định qua Microsoft Word, thư mục pdf_vi/ bên cạnh)
python src/code/translate/tools/docx2pdf.py -i "data/2025/X/trans/done" --front-matter

# Gộp các PDF chương thành một file X_vi.pdf
python src/code/translate/tools/merge_pdf.py -i "data/2025/X/trans/pdf_vi" --front-matter
```

`--front-matter` cho phép các hậu tố `preface`, `foreword`, `intro`… đứng trước các chương số.

## 8. Test

```bash
python -m unittest discover -s tests -t . -v
```

Test dùng model giả, không gọi AI và không ghi vào `data/`.
