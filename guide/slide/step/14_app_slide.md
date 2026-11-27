# 14. Trang Slide (Lecture) trên web

Ngày: 2026-11-16. Trạng thái: **đã làm** (duyệt 2026-11-16). Plan: [14_app_slide_plan.md](14_app_slide_plan.md). Hướng dẫn dùng: [../slide.md](../slide.md).

## Yêu cầu (lời anh/chị)

- "Bây giờ bạn chuyển qua bước 3 đó là xây dựng module slide được không?"
- "Khi lên lớp thì tôi trình chiếu bằng PPTX, trên máy chiếu. Chiếu thẳng từ web thì quá tốt. Có thể cho phép tải file
  xuống nhưng cái này sẽ chỉ định trong accounts."
- "Hiện tại tôi cần xây dựng giao diện trực quan nhé, khoa học nữa."
- "Chụp ảnh nó rất tốn dung lượng, cứ chuyển thành PDF đi để xem qua nội dung rồi tôi tải xuống và thuyết trình."
- Từ thiết kế 12: "Slide (Lecture)… có thể xem qua slide nếu có khung embedding slide vào." Sinh viên xem slide chỉ định
  qua Wi-Fi của lớp là module riêng, làm sau.

## Mục đích

Admin (giảng viên) tạo slide bài giảng cho từng chương của sách đã dịch và duyệt, xem lại nội dung slide ngay trên web,
rồi tải PPTX về trình chiếu bằng PowerPoint trên lớp. Giao diện trực quan: nhìn một bảng là biết chương nào đang ở
bước nào, bấm một chương là xem được slide và lời giảng.

## Mục tiêu

1. Khu vực **Slide** trên menu (đang hiện "Sắp có") thành trang thật: danh sách sách → một cuốn → hai thẻ **Xem** và **Xử lý**.
2. **Xử lý:** chạy các bước tạo slide từ web qua hàng đợi (như Translate), chọn template, thấy trạng thái từng chương.
3. **Bước mới 5 — PDF:** PowerPoint trên máy chạy server xuất PPTX → PDF. Chỉ PDF dùng để xem trên web.
4. **Xem:** PDF của chương nhúng trong trang, cạnh đó là danh sách slide (số, tiêu đề, lời giảng); bấm một slide thì PDF
   nhảy tới trang đó. Nút **Tải PPTX**, **Tải PDF**.
5. Tài liệu `guide/slide/slide.md` viết lại theo cấu trúc thư mục mới và trang web.

## Không làm / để sau

- Chế độ trình chiếu trên web, xuất ảnh từng slide (người dùng bỏ: tốn dung lượng; trình chiếu bằng PowerPoint).
- Sửa nội dung slide (`section/*.md`) trên web: vẫn sửa bằng editor qua nút **Mở file / Mở thư mục** (chỉ trên máy chạy server).
- Quyền tải file theo tài khoản (`accounts`, `is_lecture`): làm cùng module Account. Đợt này chỉ **admin** vào được Slide.
- Module cho sinh viên.

## Hiện trạng

- `src/code/slide/pipeline.py` chạy 4 bước, nhận cùng kiểu đầu vào với dịch (thư mục `data/<năm>/<Tên sách>`):
  1 `trans/done/<T>_<k>.docx` → `slide/md/<k>.md` (+ `img/`), 2 AI tóm tắt → `slide/sum/<k>.md`,
  3 AI soạn slide → `slide/section/<k>.md` (`## SLIDE n. <layout>`, `**Script:**`, `### TITLE`…),
  4 PPTX theo template → `slide/pptx/<T>_<k>.pptx` (Script vào speaker notes).
  Tham số: `-s/--step`, `-p/--part`, `-m/--model`, `-t/--template` (mặc định `base_red`), `--overwrite`, `--limit`,
  `--timeout`, `--max-requests`, `--delay`, `-v`. Template = cặp `src/assets/templates/<tên>.pptx` + `<tên>.yaml`
  (hiện có `base_red`, `base_blue`).
- **Đầu vào bước 1 chỉ là bản đã duyệt `trans/done/`.** Hiện cả 3 cuốn chưa duyệt chương nào (*Context Engineering*
  có 13 DOCX trong `docx/`). Giữ quy tắc này: duyệt là chốt kiểm tra bản dịch trước khi lên slide.
- Translate có hàng đợi `RunQueue` (một process mỗi lúc, mã 75 = hết quota thì dừng cả hàng), API `/api/translate/queue`,
  thành phần web `js/translate/queue.js`, bảng trạng thái chương trong `js/translate/process.js`.
- Máy chạy server có PowerPoint (`Office16/POWERPNT.EXE`), không có LibreOffice; `.venv` có `python-pptx`,
  không có `pywin32`.

## Cách làm đã chọn

### Xem slide trên web: PDF (cách C)

| Cách | Được | Mất | Chọn |
|---|---|---|---|
| A. Xuất ảnh từng slide | Giống hệt PPTX, làm được chế độ trình chiếu | Tốn dung lượng (người dùng không muốn) | |
| B. Vẽ lại slide bằng HTML từ `section/*.md` | Không cần PowerPoint | Phải làm lại 14 layout bằng CSS, nhìn khác PPTX | |
| **C. PPTX → PDF, nhúng PDF** | Giống PPTX, một file nhỏ mỗi chương, dễ làm | Giao diện xem là trình xem PDF của trình duyệt | **✓** |

### Bước 5 — PDF

- Thêm vào `slide/pipeline.py`: bước **5 "PDF"**, đầu vào `slide/pptx/<T>_<k>.pptx`, đầu ra `slide/pdf/<T>_<k>.pdf`
  (cùng tên với PPTX vì cả hai là file để tải). Không gọi AI. Chạy được cả dòng lệnh (`--step 5`) lẫn web.
- Xuất bằng PowerPoint qua COM, gọi `powershell.exe` từ Python (không thêm thư viện): mở PPTX chỉ đọc, không cửa sổ,
  `SaveAs(..., 32)` (ppSaveAsPDF) vào file tạm rồi đổi tên.
- **Không bao giờ đụng vào PowerPoint người dùng đang mở** (*quyết định của Claude*). PowerPoint chỉ chạy một bản và
  COM gắn vào bản đang mở, nên: nếu lúc bắt đầu bước 5 đã có `POWERPNT.EXE` chạy, bước 5 **không làm** chương nào,
  báo "PowerPoint đang mở — đóng PowerPoint rồi xuất PDF lại" (chương đó tính là lỗi, các bước khác vẫn xong). Khi bước 5
  tự mở PowerPoint, nó ghi lại PID; quá thời gian (120 giây mỗi chương) hoặc người dùng bấm Dừng thì chỉ tắt đúng PID
  đó (COM mở PowerPoint ngoài cây process của pipeline nên `killTree` không tới được).
- Máy không có PowerPoint → bước 5 báo lỗi rõ ("Máy chạy server chưa có PowerPoint"), các bước khác không ảnh hưởng.
- Bỏ qua chương đã có PDF **mới hơn** PPTX; PDF cũ hơn PPTX (đã dựng lại PPTX) thì làm lại. `--overwrite` làm lại hết.
- Mặc định của dòng lệnh đổi từ `1234` thành `12345` (*quyết định của Claude*: chạy đủ thì có luôn PDF; an toàn vì
  bước 5 không đụng PowerPoint đang mở).

### Không mất phần sửa tay (*quyết định của Claude*)

- Trước khi ghi đè `slide/sum|section/<k>.md`, `slide/pptx/*.pptx` (khi "Làm lại" hoặc đổi template), bản cũ được chép
  sang `slide/_old/<thư mục>/<tên>.<ngày-giờ>.<đuôi>` — giống Translate giữ bản cũ trong `_old/`. Không xoá gì.
- Trên web, bấm "Thêm vào hàng đợi" khi đã tick **Làm lại** và có bước 2–4 → hộp xác nhận ghi rõ chương nào sẽ bị
  làm lại và bản cũ nằm ở đâu.

### Template của từng chương (*quyết định của Claude*)

- Bước 4 ghi tên template vào thuộc tính của file PPTX (`core_properties.category = "template:<tên>"`).
- Thẻ Xem ghi template của chương đang xem; thẻ Xử lý đánh dấu chương có PPTX dựng bằng template **khác** template đang
  chọn của cuốn ("khác template — chạy lại 3–5").
- Template đang chọn của cuốn lưu trong `book.toml` `[options] slide_template`. Lưu tuỳ chọn phải **gộp** vào
  `[options]` (hiện `rememberOptions` của Translate ghi đè cả bảng — sửa luôn để hai bên không xoá của nhau).

### Hàng đợi chung

- **Một hàng đợi cho cả Translate và Slide**, mỗi lượt có `kind`: `"translate"` | `"slide"`; lệnh dựng theo `kind`.
- **Hai làn chạy song song** (*quyết định của Claude*, vì một lượt dịch có thể chạy hàng giờ và nút "Xuất PDF" không
  nên chờ nó):
  - **Làn AI**: lượt có bước gọi AI (dịch bước 3; slide bước 2, 3). Chạy lần lượt; hết quota (mã 75) → **chỉ làn AI**
    dừng, chờ "Chạy tiếp".
  - **Làn nhanh**: lượt chỉ gồm bước không gọi AI (dịch 1, 2, 4; slide 1, 4, 5). Chạy lần lượt, không bị quota chặn.
  - Một lượt có cả bước AI lẫn bước nhanh (ví dụ slide `12345`) đi trọn vào làn AI, để giữ thứ tự các bước.
  - Không chạy cùng lúc hai lượt trên **cùng một cuốn**: lượt làn nhanh chờ nếu làn AI đang chạy đúng cuốn đó.
- API chung `/api/queue` (GET, POST, DELETE `/{id}`, `/stop`, `/resume`); `/api/translate/queue` bỏ, web dùng API mới.
  Thành phần web hàng đợi dùng chung: hai làn, mỗi lượt ghi rõ **Dịch** / **Slide**, tên sách, bước, chương.
- Lỗi một lượt → chạy lượt sau (như cũ).

### Trang Slide

```
[Management] [Translate] [Slide] [Pipeline] [Account]

Slide bài giảng                                   (danh sách: mọi cuốn trong data/, năm mới trước)
┌──────────────────────────────┐ ┌──────────────────────────────┐
│ ▣ Context Engineering … 2025 │ │ ▣ RAG with Python Cookbook … │
│ Duyệt 0/13 · Slide 0 · PDF 0 │ │ Duyệt 0/12 · …               │
│ ▁▁▁▁▁▁▁▁▁▁▁▁▁ (thanh tiến độ) │ │                              │
└──────────────────────────────┘ └──────────────────────────────┘
```

Một cuốn, thẻ **Xử lý** — bảng chương × bước, đọc một hàng là biết chương đó tới đâu:

```
 Chương                    Duyệt  MD  Tóm tắt  Nội dung  PPTX  PDF
 01 From Prompts to…        ✓     ✓    ✓        ✓        ✓     ✓    [Xem] [Mở file]
 02 Building a Multi-…      ✓     ✓    ✓        –        –     –
 03 …                       ✗ chưa duyệt → [Duyệt ở Translate]
 Chạy: [☑1 ☑2 ☑3 ☑4 ☑5]  Model [codex▾]  Template [base_red▾]  ☐ Làm lại   [Thêm vào hàng đợi]
 Hàng đợi (chung với Translate) …
```

- Chọn chương bằng ô đánh dấu như Translate; mặc định các chương đã duyệt mà chưa có PDF. Các bước mặc định tick đủ
  1–5 (bỏ qua phần đã xong, nên chạy lại không tốn thêm AI); muốn chỉ dựng lại PPTX/PDF thì bỏ tick 1–3.
- **Template**: chọn trong các cặp `.pptx` + `.yaml` có trong `src/assets/templates/`; nhớ theo cuốn trong `book.toml`
  `[options] template`. Đổi template thì gợi ý chạy lại bước 3–5 (chữ chứa được khác nhau).
- Chương **chưa duyệt** (không có `trans/done/`): hàng mờ, ghi "Chưa duyệt", nút sang Translate (thẻ Xử lý của cuốn đó).
- Ô bước PDF có 3 trạng thái: có (✓), cũ hơn PPTX (⟳ cần xuất lại), chưa có (–).

Một cuốn, thẻ **Xem**:

```
┌ Chương ┐┌──────────────── PDF chương 01 (trình xem của trình duyệt) ────────────────┐┌ Slide trong chương ──┐
│ 01 ◀   ││                                                                            ││ 1  Background        │
│ 02     ││                                                                            ││    Phần lời nói đầu… │
│ 03 ·   ││                                                                            ││ 2  Nội dung chính  ◀ │
│        ││                                                                            ││    Nội dung được…    │
└────────┘└────────────────────────────────────────────────────────────────────────────┘└──────────────────────┘
 [‹ Trước]  base_red · 23 slide · cập nhật 16/11 10:20     [Tải PPTX] [Tải PDF] [Mở PDF tab mới]   [Sau ›]
```

- Cột chương: giống thẻ Đọc (ẩn/hiện được, nhớ lựa chọn, đổi chương tại chỗ không nháy); chương chưa có PDF thì mờ.
- PDF: `iframe` tới `/api/slide/…/pdf#page=N&view=FitH` (cùng cách khung "Xem sách" của Translate).
- **Danh sách slide** lấy từ chính file PPTX bằng `python-pptx`: số slide, tiêu đề (placeholder tiêu đề, không có thì
  dòng chữ đầu), lời giảng (speaker notes). Bấm một slide → PDF nhảy tới trang đó, slide đó được đánh dấu.
  Lấy từ PPTX (không lấy từ `section/*.md`) để luôn khớp với PDF, kể cả khi PPTX được sửa tay.
- Chương chưa có PDF nhưng có PPTX: báo "Chưa có PDF" + nút **Xuất PDF** (xếp lượt bước 5 cho chương đó).
- Màn hình hẹp: danh sách slide xuống dưới PDF.

### API (`/api/slide`, chỉ admin)

- `GET /books` — danh sách cuốn kèm đếm theo bước; `GET /books/{year}/{title}` — chi tiết: chương, trạng thái từng bước,
  template đang dùng, danh sách template.
- `GET …/chapters/{key}/slides` — danh sách slide (số, tiêu đề, lời giảng) đọc từ PPTX.
- `GET …/chapters/{key}/pdf` — PDF (inline); `GET …/chapters/{key}/pptx` — PPTX (tải về, tên file `<T>_<k>.pptx`).
- `POST …/open` — mở thư mục slide / file `section/<k>.md` / PPTX bằng app mặc định của máy chạy server (như Translate).
- Lượt chạy: `POST /api/queue` với `kind: "slide"`, `steps` ⊂ `12345`, `keys`, `model`, `options` (`template`,
  `overwrite`, `limit`, `timeout`).

### Mã nguồn (đề xuất của Claude)

- `src/code/slide/pdf.py` (bước 5), `src/code/slide/service.py`, `src/code/slide/api.py`, `src/code/slide/schemas.py`.
- Hàng đợi chung: `RunQueue` ra `src/code/app/` (hoặc giữ chỗ cũ, chỉ đổi API) — để builder chọn, miễn API là `/api/queue`.
- Web: `js/slide/{api,index,list,book,process,viewer}.js`, `css/slide.css`; thành phần hàng đợi dùng chung.
- `utils/bookdir.Book`: thêm `pdfPath(key)` → `slide/pdf/<T>_<k>.pdf`.

## Kiểm thử

- Pytest: bước 5 với PowerPoint giả (thay lệnh powershell): bỏ qua khi PDF mới hơn, làm lại khi cũ hơn, lỗi rõ khi
  không có PowerPoint, ghi file tạm rồi đổi tên; đọc danh sách slide từ một PPTX tạo bằng `python-pptx`
  (tiêu đề, notes, slide không có tiêu đề); API: quyền admin, 404 khi chưa có PDF, tên file tải về; hàng đợi
  dựng đúng lệnh theo `kind`, lượt Translate cũ vẫn chạy.
- Một lần chạy thật bước 5 trên máy này (PowerPoint thật) với một PPTX mẫu.
- Trình duyệt (Edge headless): danh sách, bảng Xử lý, xếp lượt, thẻ Xem với PDF + bấm slide → đổi trang, tải file.

## Để builder quyết

Tên hàm/biến, cách chia file JS/CSS, màu trạng thái, cách lấy tiêu đề slide khi layout không có placeholder tiêu đề,
thời gian chờ tối đa của PowerPoint (gợi ý 120 giây mỗi chương).

## Đã làm, và chỗ khác thiết kế

- Mã nguồn: `slide/pdf.py` + `slide/pptx2pdf.ps1` (bước 5), `slide/deck.py` (đọc PPTX), `slide/service.py`, `slide/api.py`;
  hàng đợi chung `app/services/runqueue.py` (hai làn) + `app/services/runs.py` (loại lượt, làn, dọn dẹp khi dừng) +
  `app/api/queue.py`; lệnh dịch chuyển sang `translate/command.py`. Web: `js/queue.js` (dùng chung), `js/slide/*`, `css/slide.css`.
- Template đang chọn lưu ở `[options] slide_template` (thiết kế có chỗ ghi `template`); model của Slide lưu riêng ở `slide_model`.
- Bấm một slide: trình xem PDF của trình duyệt không nhảy trang khi chỉ đổi `#page=` của PDF đã mở, nên web tải một
  khung mới ở đúng trang, đè lên khung cũ rồi bỏ khung cũ (không nháy trắng).
- Lượt "Xuất PDF" không ghi template (bước 5 không dùng template); tên lượt trong hàng đợi chỉ ghi model khi có bước AI,
  chỉ ghi template khi có bước 3–4.
- `book_task.py` gọi slide không kèm `--step`, nên giờ cũng xuất PDF (mặc định `12345`).
- Kiểm tra: pytest (bước 5 với PowerPoint giả, hàng đợi hai làn, API), một lần xuất PDF bằng PowerPoint thật
  (`READBOOK_REAL_PPT=1`), kiểm tra trình duyệt trên dữ liệu tạm (không đụng `data/` thật).
- **18/11/2026, người dùng đổi:** không bắt buộc duyệt nữa. Bước 1 lấy bản đã duyệt `trans/done/`, chưa duyệt thì
  bản `trans/docx/` (giống thẻ Đọc; `Book.slideDocx`). Bảng Xử lý của Slide: chương chưa duyệt chọn được, có nhãn
  "chưa duyệt, dùng docx/", nhưng không bao giờ được chọn sẵn và không nằm trong "không chọn = mọi chương đã duyệt"
  (*quyết định của Claude*: mỗi chương tốn 2 lần gọi AI, nên phải tick có chủ ý).
