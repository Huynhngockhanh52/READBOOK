# Trang Translate

Dịch sách trong thư viện ngay trên web: tạo cuốn dịch, chia chương, xếp lượt chạy vào hàng đợi, duyệt DOCX, đọc từng chương. Tạo, chạy và duyệt thì chỉ tài khoản **admin** dùng được. Tài khoản lớp (trang Account) chỉ thấy thẻ **Đọc**, và chỉ những chương được cấp: xem [../account/account.md](../account/account.md).

Dịch bằng dòng lệnh (cùng kết quả): [usage.md](usage.md). Cú pháp `book.toml`: [config.md](config.md). Thiết kế: [step/12_app_translate.md](step/12_app_translate.md).

## 1. Mở trang

Mở thư viện bằng `KAHs_lib.bat`, đăng nhập admin, bấm **Translate** trên thanh chức năng.

Trang danh sách gồm:
- **Hàng đợi** (chung với trang Slide, hai làn): lượt đang chạy (kèm log trực tiếp), các lượt đang chờ, vài lượt đã xong
  (mỗi lượt có mục *Log* với 40 dòng cuối: lượt lỗi tự mở, lượt xong thì gập; mục nào bạn mở hay gập thì giữ nguyên khi
  bảng tự cập nhật);
- **mỗi cuốn đang dịch một thẻ**: bìa, năm, loại file, số chương, và 5 thanh tiến độ:

  | Thanh | Đếm số chương đã có |
  |---|---|
  | Tách | file chương `trans/part/` (bước 1) |
  | Text | text trích ra `trans/text/` (bước 2) |
  | Dịch | bản dịch thô `trans/md/` (bước 3) |
  | DOCX | file Word `trans/docx/` (bước 4) |
  | Duyệt | bản đã duyệt `trans/done/` |

Trạng thái luôn đọc lại từ file trên đĩa. Chạy bằng dòng lệnh thì trang cũng thấy ngay.

**Thêm hay sửa file bằng tay trong `data/`** (thư mục sách mới có `book.toml`, file chương mới, DOCX sửa trong Word,
chương thêm vào `book.toml`…): quay lại cửa sổ trình duyệt là trang tự đọc lại thư mục, hoặc bấm **Tải lại** (cạnh ô
lọc ở trang danh sách, cạnh thẻ Đọc / Xử lý ở trang một cuốn). Chỉ phần đổi được vẽ lại: chương và bước đang chọn,
bảng chia chương đang sửa dở, chỗ đang đọc đều giữ nguyên. App không tự tạo `book.toml` hay tự thêm chương: file
có khoá chương chưa ghi trong `book.toml` thì chưa hiện, thư mục chưa có `book.toml` thì chưa thành một cuốn.
Thư mục cũ `datas/` app không đọc.

## 2. Tạo cuốn dịch

Có hai cách:
- trên trang Translate: **+ Dịch sách mới** → gõ tên (không cần dấu) → **Dịch PDF** hoặc **Dịch EPUB**;
- trong Management: mở cửa sổ một cuốn → mục **Bản dịch** → **Dịch cuốn này**. Cuốn đã có bản dịch thì nút thành **Mở bản dịch (x/y chương)**.

App tạo thư mục `data/<năm>/<Tên sách>/` và `book.toml`, với bảng chương gợi ý từ mục lục (bookmark của PDF, mục lục của EPUB). Sách không ghi năm thì vào `data/unknown/`. EPUB thường cho text sạch hơn PDF.

## 3. Thẻ Xử lý

### Chia chương

Bấm **Chia chương** để mở bảng:
- mỗi dòng: khoá (thành tên file: `01` → `trans/md/01.md`), tên chương, từ / đến trang (PDF) hoặc spine (EPUB);
- **Xoá** các mục không cần dịch (Table of Contents, Copyright, Index, About the Author…), **↑** để đổi thứ tự, **Thêm chương**;
- **Gợi ý lại từ mục lục** thay bảng bằng bản gợi ý (chưa lưu cho tới khi bấm **Lưu**).

Đổi khoảng trang của chương **đã tách** thì app cảnh báo: chạy lại bước 1 cho chương đó với *Làm lại chương đã xong*. Sửa bảng không bao giờ xoá file đã có.

### Chạy

1. Chọn bước:
   - **1** tách chương;
   - **2** trích text;
   - **3** dịch (gọi LLM, tốn quota);
   - **4** tạo DOCX.

   Nên chạy **1 + 2** trước (không tốn quota), mở `trans/text/` xem text đúng chưa, rồi mới chạy **3 + 4**.
2. Chọn model: mặc định `codex`; có `claude`, `gemini`, `non-codex`, `non-claude`.
3. Tick chương cần chạy trong bảng (không tick chương nào = cả cuốn).
4. **Tuỳ chọn thêm** (khi cần):
   - số cột chữ của PDF;
   - OCR cho PDF scan;
   - *Làm lại chương đã xong*;
   - số ký tự tối đa mỗi phần;
   - số giây tối đa mỗi lần gọi model.
5. Bấm **Thêm vào hàng đợi**. Lần sau mở lại, model và tuỳ chọn được điền sẵn (lưu trong `[options]` của `book.toml`).

### Hàng đợi

Hàng đợi dùng chung cho Translate và Slide (API `/api/queue`), mỗi lượt ghi rõ **Dịch** hay **Slide**. Có **hai làn chạy song song**:
- **Làn AI**: lượt có bước dịch (bước 3), cùng các lượt tóm tắt / soạn slide của trang Slide. Chạy lần lượt.
- **Làn nhanh**: lượt chỉ gồm bước 1, 2, 4 (tách, trích, DOCX), cùng các lượt dựng PPTX / xuất PDF của Slide. Không phải chờ làn AI.
- Một lượt có cả bước dịch lẫn bước khác (ví dụ `1234`) đi trọn vào làn AI, để giữ thứ tự các bước. Hai lượt trên **cùng một cuốn** không bao giờ chạy cùng lúc: lượt ở làn kia chờ.

- Trong một làn, các lượt chạy **lần lượt**, nên xếp nhiều cuốn để chạy qua đêm được.
- **Hết quota:** lượt đó quay về đầu làn và **chỉ làn AI dừng** (trạng thái *Đang dừng chờ*); làn nhanh vẫn chạy. Khi quota hồi, bấm **Chạy tiếp**. Chương đang dịch dở được dịch lại từ đầu.
- **Lỗi** một lượt: ghi lại (mở *Đã xong gần đây* để xem log) rồi chạy tiếp lượt sau.
- **Dừng** (mỗi làn một nút): tắt lượt đang chạy, kể cả process `claude` / `codex` con, rồi dừng làn đó. **Bỏ** để gỡ một lượt đang chờ.
- Hàng đợi chỉ nằm trong bộ nhớ: đóng `KAHs_lib.bat` thì process đang chạy bị tắt và các lượt chờ mất. Phần đã dịch vẫn còn trên đĩa.
- Log từng bước vẫn ghi vào `logs/s1.log` … `logs/s4.log` như khi chạy bằng dòng lệnh.

### Duyệt

Mỗi chương có các nút:

| Nút | Làm gì |
|---|---|
| **Mở DOCX** | Mở bằng Word trên máy chạy thư viện: bản trong `done/` nếu có, không thì `docx/` |
| **Đã duyệt** | Chép `docx/` → `done/`. Chỉ chép khi `done/` **chưa có** file, nên không bao giờ ghi đè bản bạn đã sửa trong Word |
| **Bỏ duyệt** | Chuyển file trong `done/` vào `_old/done/` (thêm dấu thời gian), không xoá |

Sửa bản dịch trong Word thì lưu thẳng vào `trans/done/<Tên sách>_<khoá>.docx`. Đó là bản dùng cho thẻ Đọc và cho phần Slide.

## 4. Thẻ Đọc

- **Cột trái:** mục lục chương (số chương, chữ phụ lục A/B; tên dài cắt còn 2 dòng, rê chuột để xem đủ). Chương chưa
  có gì để đọc thì mờ. Nút đầu thanh đọc ẩn/hiện cột này (app nhớ lựa chọn); ẩn đi thì chế độ Song ngữ rộng hơn.
- **Giữa:** bản đọc của chương, lấy theo thứ tự:

  | Nhãn | Nguồn |
  |---|---|
  | **Đã duyệt** | DOCX trong `done/` |
  | **DOCX chưa duyệt** | DOCX trong `docx/` |
  | **Bản dịch thô** | `trans/md/` (khi chưa có DOCX) |

  DOCX được chuyển sang markdown kèm mọi hình vào `trans/read/`, tự làm lại khi file DOCX thay đổi hoặc khi bộ chuyển
  được nâng cấp (`READ_VERSION` trong `translate/service.py`). Mã rác `idx_…` mà LLM chép sang bản dịch cũng được bỏ khi hiển thị.
- Đổi chương: trang cũ mờ đi trong lúc tải rồi thay bằng chương mới (không nháy trắng); đổi chế độ không tải lại chương.
- **Tiếng Việt | Song ngữ** (trên thanh đọc): chọn chế độ đọc; app nhớ lựa chọn.
  - **Song ngữ:** bản Việt bên trái, bản Anh (`trans/text/`) bên phải. Hai bên được cắt thành các hàng bắt đầu ở cùng
    một cặp heading (ghép theo số mục, thuật ngữ tiếng Anh còn giữ, từ điển nhỏ cho heading hay gặp, vị trí trong
    chương), nên heading hai bên luôn ngang nhau; trong một mục có thể lệch vài dòng. Heading không ghép được thì nằm
    trong hàng trước nó. Heading tiếng Anh lấy cùng cấp với heading Việt đã ghép (EPUB thường để mọi heading là
    `#`). Mỗi phần lớn (h1/h2) có một đường kẻ mảnh phía trên. Bản Anh được bỏ rác của EPUB (`idx_…`,
    `**O****rchestrator**`) khi hiển thị, file không đổi.
  - **Sách PDF:** bước 2 chỉ trích chữ trơn, không có heading. Khi hiển thị, app lấy **mục lục (bookmark) của file
    PDF gốc**: các mục nằm trong số trang của chương được đánh dấu thành heading, cấp theo mục lục, theo đúng thứ tự
    (tên chương bị ngắt nhiều dòng thì ghép lại). Dòng bắt đầu bằng `#` trong bản PDF là chú thích code, hiện như
    chữ thường. Không sửa file, không phải chạy lại bước nào. File PDF không có mục lục, hoặc file gốc đã bị chuyển
    đi, thì bản Anh hiện như trước (không có heading). Mục chỉ có trong bản Việt (heading người dịch thêm, ô ghi chú)
    thì nằm trong hàng trước nó.
  - Màn hình hẹp (≤ 1100px): chỉ hiện bản Việt; cuối mỗi mục có nút **English** để mở bản Anh của mục đó.
  - Chưa chạy bước 2 (không có `trans/text/`): hiện "Chưa có bản gốc (bước 2)." và bản Việt.
- **Trước / Sau** để sang chương khác. App nhớ chương đọc gần nhất của từng cuốn.
- HTML trong bản dịch luôn hiện thành chữ, không bao giờ chạy, vì nội dung do LLM viết.

## 5. Lỗi thường gặp

| Hiện tượng | Cách xử lý |
|---|---|
| Thẻ sách có dòng đỏ *Không thấy file sách* | File trong `BOOKS/` đã đổi tên hay bị xoá. Bước 2–4 vẫn chạy được; bước 1 cần sửa `source` trong `book.toml` |
| *Sách không có mục lục để gợi ý* | PDF không có bookmark: tự điền bảng chương |
| Hàng đợi *Đang dừng chờ*, lượt cuối *Hết quota* | Chờ quota hồi rồi bấm **Chạy tiếp** |
| Lượt *Lỗi* | Mở *Đã xong gần đây* xem 40 dòng log cuối; log đủ ở `logs/s<bước>.log` |
| Text trích ra lộn cột | PDF 2 cột: *Tuỳ chọn thêm* → số cột 2, tick *Làm lại chương đã xong*, chạy lại bước 2 |
