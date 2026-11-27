# Bước 11: Làm lại phần slide

## Vì sao làm lại

Code slide cũ (5 file, khoảng 3.000 dòng) chạy được nhưng đi một đường riêng so với phần dịch:

- **Lặp code:** `summary.py` và `sum2slide.py` mỗi file có khoảng 375 dòng giống nhau (gọi codex/claude, chia chunk, ghi file), phần gọi model là bản cũ của `utils/llm.py`. `setUtf8` có 6 bản, đọc YAML layout có 2 bản.
- **AI chạy trong thư mục project:** Claude tự nạp `CLAUDE.md` vào hội thoại tóm tắt (bước dịch đã sửa lỗi này).
- **Không nhận biết hết quota:** `book_task` phải dò 200 dòng output để đoán.
- **Chuỗi tiến trình con:** `book_task` → `slide/pipeline.py` → 4 script → codex; bước PowerPoint chạy mỗi chương một tiến trình.
- **Template ghi cứng** `base_book.pptx`; khóa `template.path_pptx` trong yaml không được đọc.
- **Làm quá tay cho trường hợp hiếm:** chia chunk theo heading và gộp thuật ngữ khoảng 460 dòng, nhưng file lớn nhất hiện có chỉ khoảng 75.000 ký tự nên chưa lần nào dùng tới.

## Đã thống nhất

- Làm giống phần dịch: dùng chung `utils/`, mỗi bước là một hàm, `pipeline.py` gọi thẳng các hàm, `--step 1234`, mã thoát 0/1/75, log `logs/slide1..4.log`.
- Lệnh nhận `-i data/ROOT/<sách>.pdf` như phần dịch (dùng `Book`), không nhận `-i done`.
- Bỏ bộ chia theo heading và phần gộp thuật ngữ; chương quá dài thì chia theo đoạn (`splitMd`) và gửi trong cùng hội thoại.
- Template = cặp `<tên>.pptx` + `<tên>.yaml` trong `src/assets/templates/`, chọn bằng `-t` (mặc định `base_red`).
- `base_blue.pptx` làm từ `base_book.pptx`, có layout chung với `base_red`.
- Sửa nhẹ phần dịch để hai pipeline dùng chung code; hành vi dịch giữ nguyên.

## Cấu trúc mới

```
src/code/slide/
  pipeline.py    CLI, gọi 4 bước trực tiếp
  docx2md.py     bước 1  done/X.docx        → slide/md/X.md + md/img/
  summary.py     bước 2  slide/md/X.md      → slide/sum/X_sum.md
  sum2slide.py   bước 3  slide/sum/X_sum.md → slide/section/X_slide.md
  md2pptx.py     bước 4  slide/section/…    → slide/pptx/X.pptx
  slidemd.py     đọc / kiểm tra / ghi định dạng slide Markdown (bước 3 và 4)
  layout.py      nạp <tên>.yaml, đối chiếu với <tên>.pptx
```

| Code cũ | Dòng | Code mới | Dòng |
|---|---|---|---|
| `slide/utils/docx2md.py` | 500 | `docx2md.py` | 245 |
| `summary.py` | 747 | `summary.py` | 36 |
| `sum2slide.py` | 858 | `sum2slide.py` + `slidemd.py` | 51 + 119 |
| `slide_create.py` | 660 | `md2pptx.py` | 238 |
| `conf/base_book.yaml` + 2 bản đọc yaml | | `layout.py` | 70 |
| `pipeline.py` | 244 | `pipeline.py` | 119 |
| **Tổng** | **3.009** | | **879** |

Thư mục `slide/utils/` (trùng tên với `utils/` chung) và `slide/conf/` bị bỏ.

## Phần dùng chung (sửa trong `utils/` và phần dịch)

| Chỗ | Thay đổi |
|---|---|
| `utils/steps.py` (mới) | Chuyển từ `translate/pipeline.py`: tham số chung (`addArgs`, `checkArgs`), `parseSteps`, `pickKeys`, `checkInputs`, `printTable`, `makeOpt`, `runSteps` (chạy các bước, mỗi bước một log), `report` (in kết quả, mã thoát), `rerunCmd`, `ERRORS`, `EXIT_*`. Mỗi pipeline mô tả 4 bước bằng một chuỗi đường dẫn `chain`. |
| `utils/config.py` | `INSTR_DIR`, `TPL_DIR` (thư mục prompt, template) và `readPrompt` dùng chung cho cả hai phần. |
| `utils/llm.py` | `LlmOpt` (thay `TransOpt`), `openBackend`, `sessLimit` (chuyển từ `en2vi`), `sendAll` (gửi các phần trong một hội thoại, gắn `.where = "phiên i/n"` khi lỗi), `askMd`. `SetupError`: thiếu CLI hay API key thì dừng cả bước, không tính là lỗi chương. |
| `utils/runlog.py` | `RunLog(kind="slide")` ghi `logs/slide<bước>.log`. `eachPart` tự xử lý hết quota (chương đó "dừng", các chương sau "chưa", `log.quota`). `llmParts`: `eachPart` cho bước gọi model, mở backend khi gặp chương đầu tiên cần làm. |
| `utils/bookdir.py` | `slide_dir`, `donePath`, `mdPath`, `sumPath`, `slidePath`, `pptxPath`. |
| `utils/chunk.py` | `splitMd`: Markdown ngắn hơn giới hạn giữ nguyên, dài hơn thì gom đoạn (heading đi cùng nội dung). |
| `translate/core/en2vi.py` | 137 → 61 dòng: `transBook` dùng `llmParts`, `transPart` dùng `sendAll`. Log giữ nguyên chữ ("chưa dịch (hết quota)", "dừng ở phiên 2/3…"). |
| `translate/pipeline.py` | 268 → 138 dòng, dùng `utils/steps.py`. Thông báo hết quota đổi "Đã dịch / Chưa dịch" thành "Đã xong / Chưa xong" (tính theo đầu ra của bước cuối trong `--step`). |
| `book_task.py` | Gọi thẳng `slide.pipeline.main()` với `--part` là các chương có trong `done/`; bỏ tiến trình con và việc dò quota trong output; `-m` nhận mọi model. |

## Từng bước

1. **DOCX → MD:** giữ nguyên logic cũ (chữ đậm/nghiêng, link, code, bảng, hình có chú thích), bỏ phần tự tìm file và đoán tên chương. Tên style lấy từ `md2docx.py`. DOCX trong `done/` không khớp chương nào thì log ghi `Bỏ qua DOCX không khớp tên chương nào: …`.
2. **Tóm tắt:** prompt `summary_chapter.md` (`{CONTENT}`), phần sau dùng `summary_next.md`. Các phần tóm tắt được nối lại.
3. **Nội dung slide:** `sum2slide.md` được chèn sẵn nội dung yaml của template vào `{LAYOUTS}`. Kết quả qua `parseSlides` + `checkSlides`: layout và ô phải có trong template, slide nào cũng có Script. Số slide được đánh lại liên tục; chữ trước slide đầu (lời dẫn của model) bị bỏ qua.
4. **PowerPoint:** theo các hàm trong `base_red.md`: ghép ô theo `idx`, chữ Markdown thành đoạn (bullet kế thừa từ layout, dòng thường thêm `buNone`), ảnh co vừa khung, `dropEmpty`, chân trang lấy từ slide Background, Script vào speaker notes. Ô ảnh nhận ra theo loại placeholder, không theo tên. Không thấy ảnh thì bỏ ô và log ghi `thiếu N hình` thay vì làm hỏng cả chương.

## Template

- **YAML mới** gộp `layouts` (danh sách ô) và `layout_rules` (mô tả) cũ thành một: mỗi layout có `purpose`, `use_when`, `fields` (tên ô: mô tả · sức chứa `a×b`). Có thêm mục `rules`. Sức chứa đo bằng PowerPoint. Cả file được gửi cho AI ở bước 3.
- **`layout.py`** đối chiếu yaml với `.pptx` khi nạp: thiếu layout hay thiếu ô (ví dụ lỡ đổi tên trong Master View) thì báo lỗi trước khi gọi AI.
- **`base_blue.pptx`** làm từ `base_book.pptx` (script tạm, không lưu trong repo), giữ nguyên giao diện xanh lục:
  - master đổi tên `BASE_BLUE`; bỏ 4 layout thừa (`SECTION_TITLE_AND_DESCRIPTION`, `BIG_NUMBER`, `CUSTOM_1`, `CUSTOM_1_1`); `Title only 12` → `Title only`;
  - ô số trang `FOOTNUM` (python-pptx không chép sang slide nên bản cũ không có số trang) đổi thành text box có trường số trang;
  - thêm ô `TXT_FOOT` cho 10 layout nội dung (Calibri đậm 8pt); riêng `01.tbcontent2` dời sang phải để không nằm trên mảng nền xanh;
  - khung chữ nội dung kéo xuống sát chân trang: `03.main_def` từ 4 lên 7 dòng, `03.main_non_subtitle` 8 dòng (khung cũ thấp, chữ tràn xuống khoảng trống, nên bản slide cũ có 43 ô tràn);
  - `06.thamkhao2` thành 2 cột chữ như `base_red`.
- `base_book.pptx`, `base_book2.pptx`, `base_book3.pptx` vẫn còn trong thư mục, không còn được code dùng.

## Kiểm tra

- **Test:** 60 test (43 cũ + 17 mới: `test_slidemd`, `test_md2pptx`, `test_docx2md`, `test_slidellm`, `test_steps`), tất cả qua. `test_md2pptx` dựng file bằng cả hai template thật.
- **Phần dịch:** script đối chiếu bước 1, 2, 4 vẫn khớp mốc; 12 kịch bản CLI cho cùng mã thoát và thông báo.
- **Dữ liệu thật** (bản chép trong thư mục tạm, sách *Prompt Engineering for LLMs*):
  - bước 1 cho 11 chương: 10 file md và cả 70 hình giống hệt bản cũ. Chương 01 khác vì DOCX đã được sửa sau lần chạy cũ (phần Lời nói đầu chuyển sang `_00.docx`); chạy lại code cũ trên DOCX hiện tại cho kết quả giống hệt code mới;
  - bước 4 từ các file section có sẵn, bằng `base_red` và `base_blue`: 11 chương, 429 slide mỗi bộ. Đo bằng PowerPoint: `base_red` chương 01 không có ô tràn; `base_blue` còn nhiều ô tràn vì các file section cũ viết khi chưa có giới hạn sức chứa;
  - `book_task`: đủ PPTX thì báo xong; thiếu một PPTX thì gọi slide cho đúng các chương trong `done/`; hết quota thoát 75 kèm lệnh chạy lại.
- Chưa chạy bước 2 và 3 với AI thật.

## Dữ liệu cũ

- `done/Prompt_Engineering_for_LLM_00.docx` không khớp chương nào (config gọi chương này là `preface`). Đổi tên file thành `_preface.docx` để pipeline nhận.
- Khi đổi template, nên chạy lại `--step 34 --overwrite -t <tên>` để AI viết theo sức chứa của template mới.

## Lượt tối ưu cuối

Rà lại `src/code/` theo 4 hướng (dùng lại code có sẵn, đơn giản hóa, hiệu năng, sửa đúng chỗ):

- **Bước 1 nhanh gấp khoảng 6 lần** (11 chương: 13 giây → 2 giây; đo trên sách khác: khoảng 72 → 10 giây). python-docx quét cả `styles.xml` mỗi lần hỏi style của đoạn hoặc run không gán style. `plainText` không còn tra style; run không có `rStyle` thì khỏi tra; style của đoạn chỉ tra một lần. Kết quả giống hệt từng byte.
- **Hai `main()` của pipeline** dùng chung `runSteps`, `rerunCmd`, `ERRORS`, `EXIT_STOP`; `book_task` dùng các hằng mã thoát và `listDocx` chung (`utils/bookdir.py`).
- **`readPrompt`** chuyển sang `utils/config.py` (báo `ConfigError`), nên bước 3 không còn import ngược lên `utils/steps.py`. Đường dẫn prompt và template dùng `INSTR_DIR`, `TPL_DIR`.
- **`llmParts` truyền `opt` cho hàm làm chương**, bỏ 3 chỗ `partial(..., opt=opt)`.
- **`utils/llm.py`**: `toError` dùng chung cho codex và claude; `sessLimit` tính phần dư của prompt bằng `fillPrompt`; bỏ thuộc tính `stateful` không ai đọc, tham số `retries` không ai truyền và các phép kẹp giá trị thừa của Gemini (thay bằng hằng `RETRIES`).
- **Quy ước chân trang** (`COVER`, `COVER_KEYS`, `FOOT`) khai báo một chỗ trong `slide/layout.py`; `md2pptx` dùng lại `FENCE_RE` của `slidemd`. Tên hình lấy từ `partSuffix(key)`, nên khóa chương có dấu gạch dưới không còn trùng tên hình (kết quả không đổi với các khóa hiện có).

Để lại, không làm:

- Truyền cặp đường dẫn và câu "chưa có …" từ `chain`/`NEEDS` xuống từng bước: phải đổi chữ ký hàm của 8 bước và test, lợi ít.
- Dùng chung `fence`/bảng Markdown và kiểm tra manifest với `translate/epub/`: phần EPUB chưa có test và mốc đối chiếu đã xóa, sửa vào là khó kiểm chứng.
- Cho Gemini tự nạp `env.py` lúc cần: lỗi thiếu `env.py` sẽ hiện muộn hơn.
- `base_blue.pptx` nặng 17 MB vì master có một ảnh PNG 9,2 MB và dữ liệu chỉnh ảnh 4,8 MB, nên mỗi file PPTX tạo ra cũng khoảng 17 MB. Nén ảnh bằng **Compress Pictures** trong PowerPoint sẽ nhẹ hơn nhiều, nhưng đây là lựa chọn về chất lượng hình nên để người dùng quyết định.
