# Bước III. Slide bài giảng

Quy trình một cuốn sách có 3 bước lớn:

| Bước | Việc | Kết quả |
|---|---|---|
| I. Dịch | Trang **Translate** (hoặc `translate/pipeline.py`): tách chương, trích text, dịch, tạo DOCX | `trans/docx/<Tên sách>_01.docx` |
| II. Duyệt (không bắt buộc) | Đọc, sửa DOCX, bấm **Đã duyệt** ở Translate (chép sang `trans/done/`). Chưa duyệt thì slide lấy bản trong `trans/docx/` | `trans/done/<Tên sách>_01.docx` |
| **III. Slide** | Trang **Slide** (hoặc `slide/pipeline.py`): tóm tắt, soạn slide, dựng PowerPoint, xuất PDF | `slide/pptx/…pptx`, `slide/pdf/…pdf` |

Trang này hướng dẫn bước III, trên web (mục 1) và bằng dòng lệnh (mục 3). Bước I xem [../trans/translate.md](../trans/translate.md).
Muốn làm thử ngay một chương từ đầu tới cuối: mục 10.
Thiết kế: [step/14_app_slide.md](step/14_app_slide.md). Mọi lệnh chạy từ thư mục gốc `READBOOK/`.

## 1. Trang Slide trên web

Mở thư viện bằng `KAHs_lib.bat`, đăng nhập **admin**, bấm **Slide** trên thanh chức năng. Tài khoản lớp (trang Account)
chỉ thấy thẻ **Xem** của những chương được cấp, nút **Tải PPTX** chỉ khi admin bật: xem [../account/account.md](../account/account.md).

**Trang danh sách:** hàng đợi (chung với Translate) ở trên, rồi mỗi cuốn một thẻ với 3 thanh tiến độ:

| Thanh | Đếm số chương |
|---|---|
| Duyệt | đã duyệt (có `trans/done/`) |
| PPTX | đã có file PowerPoint |
| PDF | đã có PDF, xem được trên web |

Bấm một thẻ: cuốn đã có PDF mở thẻ **Xem**, chưa có thì mở thẻ **Xử lý**.

### Thẻ Xử lý

Bảng chương × bước, đọc một hàng là biết chương đó tới đâu:

| Cột | ✓ khi có |
|---|---|
| Duyệt | `trans/done/<Tên sách>_01.docx` |
| MD | `slide/md/01.md` (bước 1) |
| Tóm tắt | `slide/sum/01.md` (bước 2, AI) |
| Nội dung | `slide/section/01.md` (bước 3, AI) |
| PPTX | `slide/pptx/<Tên sách>_01.pptx` (bước 4) |
| PDF | `slide/pdf/<Tên sách>_01.pdf` (bước 5). **⟳** = PDF cũ hơn PPTX (đã dựng lại PPTX), cần xuất lại |

- Slide làm từ **bản đã duyệt** (`trans/done/`); chương **chưa duyệt** thì làm từ bản trong `trans/docx/` và có nhãn
  **chưa duyệt, dùng docx/**. Chương chưa duyệt không bao giờ được chọn sẵn (mỗi chương tốn 2 lần gọi AI): tự tick.
  Nút **Duyệt ở Translate** mở đúng cuốn đó ở Translate.
- Chương **chưa có DOCX** hiện mờ, không chọn được; nút **Dịch ở Translate** mở cuốn đó để dịch (bước 3–4).
- Nhãn **khác template** = PPTX của chương được dựng bằng template khác template đang chọn.
- Nút mỗi hàng: **Xem**, **Mở nội dung** (mở `slide/section/01.md` bằng app mặc định để sửa), **Mở PPTX** (mở bằng PowerPoint). Các nút "Mở" mở file trên máy chạy thư viện.

Chạy:
1. Chọn chương (mặc định: các chương đã duyệt mà chưa có PDF hoặc PDF đã cũ). Không chọn chương nào = mọi chương đã duyệt.
   **Chọn hết** chọn mọi chương có DOCX, kể cả chương chưa duyệt.
2. Chọn bước (mặc định đủ **1–5**: phần đã xong được bỏ qua, nên chạy lại không tốn thêm AI), model (dùng ở bước 2, 3), template.
3. **Làm lại**: làm lại chương đã xong ở các bước đã chọn. Với bước 2–4, web hỏi lại trước, và bản cũ (tóm tắt, nội dung, PPTX — có thể đã sửa tay) được chép vào `slide/_old/<thư mục>/<tên>.<ngày-giờ>.<đuôi>` trước khi ghi đè. Không xoá gì.
4. Bấm **Thêm vào hàng đợi**. Model và template được nhớ cho cuốn đó (`[options] slide_model`, `slide_template` trong `book.toml`).

Đổi template: chương đã có slide giữ template cũ. Muốn dựng theo template mới thì chạy lại bước 3–5 với **Làm lại** (mỗi template chứa được lượng chữ khác nhau nên soạn lại cả bước 3).

### Thẻ Xem

- Bên trái: danh sách chương (nút ở thanh trên để ẩn/hiện). Chương chưa có slide bị khoá; chương có PPTX mà chưa có PDF hiện nhạt.
- Giữa: PDF của chương trong trình xem PDF của trình duyệt.
- Bên phải: danh sách slide — số, tiêu đề, lời giảng (speaker notes) — đọc từ chính file PPTX nên luôn khớp với PDF. **Bấm một slide thì PDF nhảy tới trang đó.**
- Thanh trên: template, số slide, giờ xuất PDF, **Tải PPTX** (để trình chiếu bằng PowerPoint trên lớp), **Tải PDF**, **Mở PDF tab mới**, **‹ Trước / Sau ›**.
- Chương có PPTX mà chưa có PDF (hoặc PDF cũ): nút **Xuất PDF** xếp một lượt bước 5 cho chương đó vào làn nhanh; xong thì trang tự hiện PDF.
- Màn hình hẹp: danh sách slide nằm dưới PDF. Điện thoại thường không hiện PDF trong trang: dùng **Mở PDF tab mới**.

### Hàng đợi chung

Translate và Slide dùng chung một hàng đợi, chia **hai làn chạy song song**:

| Làn | Gồm | Ghi chú |
|---|---|---|
| **Làn AI** | lượt có bước gọi AI: dịch (bước 3 của Translate), tóm tắt, soạn slide (bước 2, 3 của Slide) | Có thể chạy hàng giờ. Hết quota: **chỉ làn này dừng**, bấm **Chạy tiếp** khi quota hồi |
| **Làn nhanh** | lượt chỉ gồm bước không gọi AI: tách, trích, DOCX, MD, PPTX, PDF | Không phải chờ làn AI |

- Một lượt có cả bước AI lẫn bước thường (ví dụ Slide `12345`) đi trọn vào làn AI, để giữ thứ tự các bước.
- Không bao giờ có hai lượt chạy cùng lúc trên **cùng một cuốn**: lượt của làn kia chờ ("Đang chờ: cuốn này đang chạy ở làn kia").
- **Dừng** (mỗi làn một nút): tắt lượt đang chạy (cả process con), làn đó dừng. **Bỏ**: gỡ một lượt đang chờ.
- Hàng đợi chỉ nằm trong bộ nhớ: đóng `KAHs_lib.bat` thì các lượt đang chờ mất; phần đã làm vẫn còn trên đĩa.

## 2. Cần có

| Thứ | Ghi chú |
|---|---|
| Cuốn sách trong `data/<năm>/<Tên sách>/` (có `book.toml`) | Tạo ở trang Translate |
| DOCX của chương | Bản đã duyệt `trans/done/` (bấm **Đã duyệt** ở Translate: chép `docx/` → `done/`), không có thì bản `trans/docx/` (bước 4 của Translate). Tên file `<Tên sách>_<khoá chương>.docx` |
| Một model AI (bước 2, 3) | Codex CLI, Claude Code CLI (đã đăng nhập) hoặc Gemini, giống khi dịch |
| **PowerPoint** trên máy chạy thư viện (bước 5) | Xuất PDF qua PowerPoint (COM). Không có PowerPoint thì bước 5 báo "Máy chạy server chưa có PowerPoint"; các bước khác vẫn chạy |
| Font trên máy trình chiếu | Template dùng Nunito Black (tiêu đề), Times New Roman (nội dung), Calibri (chân trang), **Fry Pro** (số mục lục). Fry Pro không nhúng được vào file, nên máy chưa cài sẽ hiện số mục lục bằng font khác |

Sửa DOCX trước khi duyệt:
- **Giữ các style của template Word**: `Heading 1`, `KC H2`, `KC H3`, `KC H4` thành tiêu đề; `KC DEF` thành khối định nghĩa; `Command` thành code. Gõ chữ thường rồi tự in đậm, phóng to thì bước 1 chỉ thấy một dòng chữ đậm, không biết đó là tiêu đề mục.
- **Hình muốn đưa lên slide phải có chú thích** ngay đoạn bên dưới, bắt đầu bằng `Hình`, `Ảnh`, `Figure`, `Sơ đồ`, `Biểu đồ`… hoặc dùng style `Caption`. Hình không có chú thích bị coi là hình trang trí và bỏ qua; log ghi `bỏ N hình không có chú thích`.

## 3. Chạy bằng dòng lệnh

```bash
python src/code/slide/pipeline.py -i "data/2025/<Tên sách>"
```

Chạy đủ 5 bước cho mọi chương, template `base_red`. Nên chạy từng chặng để xem lại giữa chừng:

```bash
python src/code/slide/pipeline.py -i "data/2025/X" -s 1 -p 01,02    # DOCX → Markdown, không tốn quota
python src/code/slide/pipeline.py -i "data/2025/X" -s 23 -p 01,02   # AI tóm tắt và soạn nội dung slide
python src/code/slide/pipeline.py -i "data/2025/X" -s 45 -p 01,02   # dựng PowerPoint và xuất PDF, không tốn quota
```

`book_task.py` gọi đúng lệnh này (đủ 5 bước) cho các chương đã có trong `trans/done/`.

| Tham số | Ý nghĩa |
|---|---|
| `-i` | Thư mục sách `data/<năm>/<Tên sách>` (hoặc file `book.toml` của nó) |
| `-s`, `--step` | Các bước cần chạy, mặc định `12345`. Ví dụ `1`, `23`, `45`, `5` |
| `-p`, `--part` | Chỉ chạy một số chương, ví dụ `01,03`. Chương chưa có DOCX (cả `done/` lẫn `docx/`) mà chạy từ bước 1 thì dừng ngay, báo chương nào |
| `-m`, `--model` | `codex` (mặc định), `claude`, `gemini`, `non-codex`, `non-claude` |
| `-t`, `--template` | Template slide, mặc định `base_red` (mục 5) |
| `--overwrite` | Làm lại chương đã xong, **chỉ ở các bước có trong `--step`**. Bước 2–4: bản cũ được chép vào `slide/_old/` trước |
| `-v` | In bảng trạng thái từng chương và tiến độ từng phiên gửi AI |
| `--limit`, `--timeout`, `--max-requests`, `--delay` | Giống khi dịch |

## 4. Năm bước bên trong

```
data/<năm>/<Tên sách>/
  trans/done/<Tên sách>_01.docx        bản đã duyệt (bước II); chưa duyệt thì bước 1 lấy trans/docx/<Tên sách>_01.docx
  slide/
    md/01.md  + md/img/01.1.jpg         bước 1: DOCX → Markdown, tách hình có chú thích
    sum/01.md                           bước 2: AI tóm tắt chương
    section/01.md                       bước 3: AI soạn nội dung từng slide theo layout
    pptx/<Tên sách>_01.pptx             bước 4: dựng PowerPoint theo template
    pdf/<Tên sách>_01.pdf               bước 5: PowerPoint xuất PDF (để xem trên web)
    _old/sum|section|pptx/…             bản cũ trước khi bị làm lại
```

| Bước | Gọi AI | Làm gì |
|---|---|---|
| 1 DOCX → MD | không | Đọc style để biết tiêu đề, danh sách, code, bảng; lưu hình có chú thích thành `img/<khoá>.<số>.jpg` |
| 2 tóm tắt | có | Prompt `src/instructions/summary_chapter.md`. Mỗi chương một hội thoại |
| 3 nội dung slide | có | Prompt `src/instructions/sum2slide.md` kèm danh sách layout và sức chứa của template. Kiểm tra trước khi ghi: tên layout, tên ô phải đúng, slide nào cũng có lời giảng |
| 4 PowerPoint | không | Điền chữ và hình vào từng ô của layout; ghi tên template vào thuộc tính file (`template:<tên>`) để web biết |
| 5 PDF | không | PowerPoint trên máy mở PPTX (chỉ đọc, không cửa sổ), lưu PDF vào file tạm rồi đổi tên. Bỏ qua chương có PDF mới hơn PPTX; PDF cũ hơn thì xuất lại |

Quy tắc chung:
- **Bỏ qua phần đã xong**, **kiểm tra đầu vào trước** (thiếu đầu vào thì dừng trước khi gọi AI), **lỗi một chương** chỉ ghi lại, các chương khác chạy tiếp; **lỗi hay hết quota giữa chừng** thì chương đó chưa có file, lần sau làm lại cả chương.
- **Bước 5 không bao giờ đụng vào PowerPoint bạn đang mở.** Nếu đang có PowerPoint chạy (ví dụ đang trình chiếu), bước 5 không làm gì và báo "PowerPoint đang mở — đóng PowerPoint rồi xuất PDF lại". Khi một chương quá 120 giây, hoặc bấm **Dừng** trên web, chỉ bản PowerPoint do bước 5 tự mở bị tắt — và chỉ khi nó không có cửa sổ nào hiện lên (nếu bạn vừa mở file trong chính bản đó, hoặc PowerPoint đang hiện hộp thoại, thì để nguyên).
- **Mỗi lúc chỉ một lần xuất PDF trên cả máy** (PowerPoint chỉ chạy một bản): lượt thứ hai chờ lượt đầu xong chương đang làm rồi mới xuất.

## 5. Chọn template

| Template | Giao diện | Khổ | Ví dụ sức chứa ô nội dung `03.main_def` |
|---|---|---|---|
| `base_red` (mặc định) | Nền đỏ, thẻ kem, dải tiêu đề đỏ có huy hiệu trống đồng | 13,3 × 7,5 inch | 95 ký tự × 9 dòng |
| `base_blue` | Xanh lục, giao diện template cũ `base_book` | 10 × 5,6 inch | 88 ký tự × 7 dòng |

- Hai template có cùng 14 layout: mở đầu chương, mục lục 4 mục và 3 mục, chuyển mục lớn, nội dung (có hoặc không có tiêu đề phụ), hai cột, chữ + hình (2 kiểu), tài liệu tham khảo (1 và 2 cột), chỉ tiêu đề, kết thúc (2 kiểu).
- **Đổi template thì chạy lại bước 3–5** (`-s 345 --overwrite -t base_blue`), vì mỗi template chứa được lượng chữ khác nhau.
- Mỗi template là một cặp file cùng tên trong `src/assets/templates/`: `<tên>.pptx` (khung slide) và `<tên>.yaml` (mô tả layout cho AI). Trang web chỉ liệt kê template có đủ hai file. Sửa giao diện trong **View › Slide Master** của file `.pptx`, nhưng **giữ nguyên tên layout và tên các ô** (`TITLE`, `TXT1`…, xem bằng Alt+F10). Chi tiết: [`src/assets/templates/base_red.md`](../../src/assets/templates/base_red.md).
- Template mới, ví dụ `base_green`: chép thêm cặp `base_green.pptx` + `base_green.yaml`, giữ cùng tên layout và tên ô.

## 6. Sửa nội dung slide trước khi dựng PowerPoint

File `slide/section/01.md` (nút **Mở nội dung** trên web) là nội dung từng slide. Sửa tay rồi chạy lại bước 4–5 với Làm lại (`-s 45 -p 01 --overwrite`).

```markdown
## SLIDE 4. 04.main2col

**Script:** Lời giảng của slide này (vào phần ghi chú người nói).

### TITLE

Cuốn sách này dành cho ai?

### TXT1

**Đối tượng chính**
- Kỹ sư xây dựng sản phẩm phần mềm
  - Ý con: thụt 2 dấu cách

### IMG1

img/01.3.jpg
```

- `## SLIDE N. <layout>`: tên layout phải có trong file yaml của template. Số N không quan trọng; khi dựng sẽ đánh lại từ 1.
- `**Script:**`: bắt buộc, thành ghi chú người nói (hiện ở cột lời giảng của thẻ Xem).
- `### <ô>`: chỉ dùng các ô của layout đó (xem `fields` trong yaml). Ô không dùng thì bỏ hẳn.
- Trong ô: `- ` gạch đầu dòng, thụt 2 dấu cách là ý con, `**đậm**`, `*nghiêng*`. Bảng thành mỗi hàng một dòng.
- `IMG1`: đường dẫn hình trong `slide/md/img/` (viết `img/01.3.jpg`) hoặc `![chú thích](img/01.3.jpg)`.
- Chân trang ("tên sách · tên chương") tự lấy từ slide `Background` đầu tiên.

**Sửa thẳng trong PowerPoint:** làm lại bước 4 sẽ dựng lại file; bản đã sửa vẫn còn trong `slide/_old/pptx/`. Muốn sửa lâu dài thì sửa file nội dung (mục này). PPTX sửa tay rồi chỉ cần xuất PDF lại: chạy bước 5 (PDF cũ hơn PPTX được xuất lại, không cần Làm lại).

## 7. Sửa và chạy lại

| Muốn | Trên web (thẻ Xử lý) | Dòng lệnh (sau `slide/pipeline.py -i "data/<năm>/<sách>"`) |
|---|---|---|
| Sửa DOCX đã duyệt chương 03, làm lại slide | chọn 03, bước 1–5, Làm lại | `-p 03 --overwrite` |
| Slide chương 03 đã làm từ `docx/`, nay duyệt bản có sửa | Đã duyệt ở Translate, rồi chọn 03, bước 1–5, Làm lại | `-p 03 --overwrite` |
| Sửa tay nội dung slide chương 03 | Mở nội dung, sửa, rồi chọn 03, bước 4–5, Làm lại | `-s 45 -p 03 --overwrite` |
| Đổi sang template xanh | Template `base_blue`, bước 3–5, Làm lại | `-s 345 --overwrite -t base_blue` |
| AI soạn slide chưa ưng, soạn lại chương 05 | chọn 05, bước 3–5, Làm lại | `-s 345 -p 05 --overwrite` |
| Chỉ xuất lại PDF | thẻ Xem, **Xuất PDF**; hoặc bước 5 | `-s 5` |

## 8. Log, mã thoát, hết quota

Mỗi bước ghi nối thêm vào `logs/slide<bước>.log`, mỗi chương một dòng:

```
================================================================
Slide5. Prompt Engineering for LLMs | 2026-11-16 10:20
  [01] xong | 2.1 MB
  [02] đã có
  [03] lỗi: PowerPoint đang mở — đóng PowerPoint rồi xuất PDF lại
  Tổng: 1 xong, 1 bỏ qua, 1 lỗi | 14s | mã thoát 1
```

- **Mã thoát:** `0` xong, `1` có lỗi, `75` hết quota, `130` dừng bằng Ctrl+C.
- **Hết quota:** pipeline in danh sách chương đã xong / chưa xong và lệnh chạy lại. Trên web, làn AI dừng chờ **Chạy tiếp**.

## 9. Lỗi thường gặp

| Thông báo | Nguyên nhân | Cách xử lý |
|---|---|---|
| `Chương 03 chưa có DOCX trong trans/done/ hay trans/docx/ (đầu vào bước 1)` | Chương chưa dịch xong (chưa có DOCX) | Dịch và tạo DOCX ở Translate (bước 3–4), hoặc bỏ chương đó (`-p`) |
| `PowerPoint đang mở — đóng PowerPoint rồi xuất PDF lại` | Có PowerPoint đang chạy trên máy chạy thư viện | Lưu và đóng PowerPoint, rồi **Xuất PDF** (hoặc `-s 5`) lại |
| `Một lượt khác đang xuất PDF bằng PowerPoint; thử lại sau` | Lượt khác giữ PowerPoint quá lâu (hơn 3 phút) | Chờ lượt kia xong rồi xuất lại |
| `Máy chạy server chưa có PowerPoint` | Máy chưa cài Microsoft PowerPoint | Cài Office; trong lúc đó vẫn tải PPTX được |
| `PowerPoint không xong sau 120 giây` | PowerPoint bị treo (hộp thoại kích hoạt Office, file hỏng…) | Mở PPTX bằng PowerPoint xem có hộp thoại gì không, đóng lại rồi xuất lại |
| `Không tìm thấy …\base_xxx.pptx. Template cần cả base_xxx.pptx và base_xxx.yaml.` | Gõ sai tên template, hoặc thiếu một trong hai file | Kiểm tra `-t` và thư mục `src/assets/templates/` |
| `base_red.pptx không khớp base_red.yaml: layout '03.main_def' thiếu ô TXT1` | Đã đổi tên hoặc xoá một ô trong Slide Master | Mở Slide Master, Alt+F10, đặt lại đúng tên ô |
| `[05] lỗi: Slide 7: layout '…' không có trong template` | AI dùng sai tên layout hoặc tên ô | Chạy lại bước 3 cho chương 05; chương lỗi chưa có file nên không cần Làm lại |
| `[02] xong \| 40 slide \| thiếu 1 hình` | `IMG1` trỏ tới hình không có trong `slide/md/img/` | Sửa đường dẫn trong file nội dung, rồi bước 4–5 với Làm lại |
| `bỏ N hình không có chú thích` (bước 1) | Hình trong DOCX không có dòng chú thích ngay dưới | Thêm chú thích `Hình …` vào DOCX đã duyệt, rồi bước 1 với Làm lại |
| `Không tìm thấy lệnh 'codex' trong PATH` | Chưa cài hoặc chưa đăng nhập CLI | Cài, đăng nhập, hoặc đổi model |
| Chữ tràn khung trong PowerPoint | Nội dung dài hơn sức chứa, hay gặp khi đổi template mà không soạn lại | Chạy lại bước 3–5 với template đó, hoặc rút gọn file nội dung |
| Số mục lục hiện sai font | Máy chưa cài Fry Pro | Cài font Fry Pro |

## 10. Làm thử trên web: một chương từ bản dịch tới slide

**Ví dụ đã làm sẵn** (18/11/2026), để xem kết quả trước khi tự làm: *Hands-On RAG for Production*, chương 01.

| Chặng | Kết quả |
|---|---|
| Translate bước 3–4 (model claude) | 49 nghìn → 52 nghìn ký tự tiếng Việt, 7 phút; `trans/docx/Hands-On RAG for Production_01.docx` |
| Slide bước 1 | từ bản **chưa duyệt** trong `docx/` (log ghi `bản chưa duyệt (docx/)`), 0 hình (xem lưu ý dưới) |
| Slide bước 2–3 (model claude) | tóm tắt 4 phút, soạn slide 13 phút |
| Slide bước 4–5 (template base_red) | **47 slide**, đủ lời giảng ở cả 47 slide; PDF 8,1 MB, xuất trong 14 giây |

Xem: Slide → *Hands-On RAG for Production* → **Xem** → chương 01.

Lưu ý về hình: bước tạo DOCX của Translate hiện chưa nhúng hình vào Word, chỉ ghi dòng chú thích của hình, nên slide
chưa có hình nào. Muốn có hình trên slide thì chèn hình vào DOCX (kèm dòng chú thích `Hình …` ngay dưới, mục 2), rồi
làm lại slide từ bước 1.

**Tự làm chương 02 của cùng cuốn, trên web:**

1. Lần đầu sau khi cập nhật code: đóng cửa sổ `KAHs_lib.bat`, mở lại, rồi nhấn **Ctrl+Shift+R** trên trình duyệt.
2. **Dịch.** Translate → thẻ *Hands-On RAG for Production* → **Xử lý**. Tick chương **02**, giữ bước **3 Dịch** và
   **4 Tạo DOCX** (mặc định), model **claude** (đã điền sẵn) → **Thêm vào hàng đợi**. Lượt vào **Làn AI**; chương
   khoảng 50 nghìn ký tự mất chừng 7 phút. Mở mục *Log* của lượt trong hàng đợi để theo dõi.
3. **Xem sơ bản dịch.** Thẻ **Đọc** → chương 02 (chế độ *Song ngữ* để so với bản gốc). Thấy ổn là làm slide được
   ngay, **không cần bấm Đã duyệt**. Muốn sửa thì ở thẻ Xử lý bấm **Mở DOCX**, sửa trong Word, lưu, rồi quay lại
   trình duyệt (trang tự đọc lại).
4. **Tạo slide.** Slide → thẻ *Hands-On RAG for Production* → **Xử lý**. Chương 02 có nhãn **chưa duyệt, dùng docx/**.
   Tick **02**, giữ bước **1–5**, model, template **base_red** → **Thêm vào hàng đợi**. Lượt vào Làn AI: tóm tắt và soạn
   slide (2 lần gọi AI), rồi dựng PowerPoint và xuất PDF.
   - **Đóng PowerPoint** trước khi lượt tới bước 5. Nếu quên, bước 5 báo "PowerPoint đang mở…": đóng PowerPoint rồi
     bấm **Xuất PDF** ở thẻ Xem.
5. **Xem.** Thẻ **Xem** → chương 02: PDF ở giữa, danh sách slide kèm lời giảng bên phải, bấm slide nào PDF nhảy tới
   trang đó. **Tải PPTX** để trình chiếu trên lớp.
6. **Chưa ưng?** Sửa nội dung slide rồi dựng lại (mục 6), hoặc cho AI soạn lại (mục 7: bước 3–5, Làm lại).
   Sau này duyệt bản DOCX có sửa thì làm lại slide từ bước 1 (mục 7).
