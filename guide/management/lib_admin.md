# Thao tác trên trang Quản trị

Trang **Quản trị** chạy các công cụ xử lý thư viện ngay trên web (không cần terminal) và cho chỉnh tay lộ trình học. Chỉ tài khoản `admin` thấy trang này. Cách bật thư viện xem [lib_start.md](lib_start.md).

Mở trang: đăng nhập `admin` → bấm **Quản trị** trên header.

![Trang Quản trị: số liệu, LLM, 4 công cụ, nhật ký](lib_flow/images/man-hinh/15-quan-tri-cong-cu.png)

## 1. Bố cục

Trên cùng là dòng **số liệu**: `281 cuốn` · `có tóm tắt` · `có cấp độ` · `bạn đã sửa tay` · `file chờ trong BOOKS\adds`. Bên dưới là **3 thẻ** (trang nhớ thẻ bạn mở lần trước):

| Thẻ | Nội dung |
|------|----------|
| **Công cụ** | Hàng **LLM** (model, số cuốn gọi song song); 4 thẻ công cụ: Quét lại thư mục, Xử lý sách mới, Viết tóm tắt, Tạo lộ trình học; khung **Nhật ký** có nút **Dừng** (mục 2–4) |
| **Quản lý sách** | Bảng mọi cuốn sách: lọc theo đánh dấu, nguồn, cấp độ, trạng thái, chưa có tóm tắt; sửa cấp độ, trạng thái, đánh dấu, nguồn ngay trên từng dòng (mục 4b) |
| **Không gian lộ trình** | Tạo lộ trình riêng, kéo thả sách theo cấp độ và cột, kéo từ cuốn này sang cuốn kia để nối mũi tên (mục 5) |

"Cấp độ" chỉ có khi cuốn đó đã có tóm tắt, vì LLM gán cấp độ cùng lúc viết tóm tắt. Lộ trình học chỉ nối các cuốn đã có cấp độ.

## 2. Chọn LLM

| Lựa chọn | Cần gì | Ghi chú |
|----------|--------|---------|
| **Claude CLI (claude -p)** | Claude Code CLI đã đăng nhập | Mặc định. Tốn quota gói Claude của bạn |
| **Codex CLI** | Codex CLI đã đăng nhập | Dùng khi hết quota Claude |
| **Gemini API** | API key trong `config/env.py` | |

**Gọi song song** (1–6): số cuốn gửi cho LLM cùng lúc. Nên để **3**. Tăng lên thì nhanh hơn nhưng hết quota nhanh hơn.

Một lượt tham khảo: 29 cuốn, Claude CLI, 3 song song, mất **5 phút 23 giây** (khoảng 11 giây mỗi cuốn tính trung bình). Cả 281 cuốn khoảng 50–60 phút.

## 3. Bốn công cụ

Mỗi lần chỉ chạy **một** công cụ. Khi một công cụ đang chạy, các nút khác bị mờ.

### Quét lại thư mục

- **Khi nào:** vừa chép, xoá, đổi tên sách thẳng trong `BOOKS`; hoặc vừa sửa file `.md` trong `data/management/summaries` / `data/management/paths` bằng editor.
- **Làm gì:** đọc lại `BOOKS`, tạo ảnh bìa và mục lục cho file mới, nhập các file `.md` đã thay đổi.
- **LLM:** không dùng. Chạy vài giây đến vài phút.
- Giống nút ⟳ trên header.

### Xử lý sách mới

- **Khi nào:** vừa chép sách vào `READBOOK\BOOKS\adds\`.
- **Thẻ hiện danh sách file đang chờ.** Trang chỉ đọc danh sách này khi mở; chép file lúc trang đang mở thì bấm **F5** để trang thấy file mới.
- **Làm gì:** với từng file:
  1. đặt tên `Tên sách (Năm).pdf` theo metadata, bỏ rác kiểu `(z-lib.org)`;
  2. file đã có trong thư viện thì chuyển sang `BOOKS\adds\_trung\` để bạn tự xem (không xoá gì); cùng tên khác định dạng thì thành cặp PDF + EPUB;
  3. chuyển vào `BOOKS`, tạo bìa, mục lục;
  4. LLM viết tóm tắt, gán lĩnh vực, tag, cấp độ;
  5. tạo lại lộ trình của các nhánh có sách mới (trừ nhánh bạn đã chỉnh tay).
- Hết quota giữa chừng thì sách vẫn đã vào thư viện (bước 1–3 không cần LLM). Sau đó chạy **Viết tóm tắt** rồi **Tạo lộ trình học** để làm nốt.

### Viết tóm tắt

| Ô | Ý nghĩa |
|---|---------|
| **Số cuốn** | Tối đa bao nhiêu cuốn trong lượt này. `0` = tất cả cuốn chưa có tóm tắt. Mặc định 30 |
| **Viết lại cả cuốn đã có** | Tick thì viết lại cả cuốn đã có tóm tắt do LLM viết. **Không tick** thì chỉ viết cuốn còn thiếu |

- Cuốn **bạn đã sửa tay** (bấm **Sửa thông tin** → **Lưu thay đổi**, hoặc kéo thẻ sang cột cấp độ khác) và cuốn **Đã duyệt** (mục 4b) **không bao giờ** bị ghi đè, kể cả khi tick *Viết lại cả cuốn đã có*. Nếu cuốn đó còn trống tóm tắt, LLM vẫn viết phần còn trống (tóm tắt, học được gì, tag) và giữ nguyên lĩnh vực, cấp độ bạn đã đặt.
- Thứ tự: lần lượt xen kẽ các lĩnh vực lớn, nên một lượt nhỏ (vd 30 cuốn) đã trải đều thư viện.
- Mỗi cuốn được ghi thành `data/management/summaries/<tên sách>.md` ngay khi xong. Dừng giữa chừng cũng không mất các cuốn đã xong.
- Prompt: `src/instructions/book_summary.md`.

### Tạo lộ trình học

| Ô | Ý nghĩa |
|---|---------|
| **Nhánh** | `Tất cả` hoặc một nhánh. Chỉ liệt kê nhánh có từ 2 cuốn đã có cấp độ trở lên |
| **Ghi đè nhánh đã chỉnh tay** | Tick thì LLM viết lại cả nhánh bạn đã sửa mũi tên. Không tick thì các nhánh đó được giữ nguyên |

- Mỗi nhánh khoảng 10 giây; 13 nhánh lần trước mất 2 phút 17 giây.
- Kết quả ghi vào `data/management/paths/<nhánh>.md`.
- LLM có thể trả về 0 mũi tên cho một nhánh (các cuốn đọc độc lập). Trang Roadmap khi đó ghi *"Các cuốn trong nhánh này đọc độc lập…"*.
- Prompt: `src/instructions/book_path.md`.

## 4. Nhật ký

- Dòng đầu: tên công cụ, trạng thái **Đang chạy / Đang dừng / Xong / Đã dừng / Lỗi**, giờ bắt đầu, số giây đã chạy.
- Bên dưới: từng dòng tiến độ, ví dụ `[Practical Binary Analysis (2018)] xong: Trung cấp, 2 lĩnh vực (12/30)`.
- Công cụ chạy **trên server**, không phải trong trình duyệt:
  - chuyển sang trang khác, tải lại trang, hay đóng tab đều không làm nó dừng; mở lại trang Quản trị là thấy tiếp tiến độ;
  - đóng cửa sổ `KAHs_lib.bat` thì công cụ dừng ngay. Các cuốn đang gọi LLM dở bị bỏ; nên dùng nút **Dừng**.
- **Nút Dừng** (góc phải khung Nhật ký, chỉ hiện khi công cụ đang chạy):
  - bấm thì trạng thái thành **Đang dừng**: không bắt đầu cuốn hay nhánh mới;
  - các cuốn đang gọi LLM chạy nốt và **được lưu**, thường mất dưới 1 phút (Tạo lộ trình học chỉ chờ nhánh đang làm);
  - xong thì trạng thái thành **Đã dừng**, các công cụ bấm được lại;
  - muốn làm tiếp thì chạy lại đúng công cụ đó: cuốn đã có tóm tắt được bỏ qua;
  - **Quét lại thư mục** chạy nhanh nên không có nút Dừng.
- Chạy xong: góc màn hình báo *"…: xong"*, *"…: đã dừng"* hoặc *"có lỗi, xem nhật ký"*, và dữ liệu cả app tự tải lại.

## 4b. Quản lý sách

![Quản lý sách](lib_flow/images/man-hinh/17-quan-tri-quan-ly-sach.png)

**Lọc** (kết hợp được với nhau):
- ô **Tìm** theo tên, tag, nội dung, không cần dấu;
- **Cấp độ**, **Trạng thái đọc**, **Nguồn** (*Mọi nguồn* / *Đã sửa tay* / *Đã duyệt* / *LLM viết* / *Máy đoán*, kèm số cuốn), ô tick **Chưa có tóm tắt**;
- hàng nút **đánh dấu**: Tất cả / Yêu thích / Quan trọng / Chú ý / Xem thêm / Chưa đầy đủ / Chưa đánh dấu, mỗi nút kèm số cuốn. Bấm lại nút đang chọn để bỏ lọc.

**Sửa ngay trên dòng** (lưu luôn, không cần bấm Lưu):
- **Cấp độ**: đổi cấp độ thì cuốn đó thành *đã sửa tay* (LLM không ghi đè nữa);
- **Trạng thái**: Chưa đọc / Đang đọc / Đã đọc;
- **Đánh dấu**: 5 biểu tượng (sao = Yêu thích, cờ = Quan trọng, tam giác = Chú ý, bookmark = Xem thêm, đồng hồ cát = Chưa đầy đủ). Bấm để bật/tắt; đánh dấu không làm cuốn sách thành *đã sửa tay*;
- cột **Nguồn**: ô chọn, lưu ngay khi chọn:
  - *LLM viết*: LLM viết, chưa duyệt. LLM được viết lại khi chạy **Viết tóm tắt** có tick *Viết lại cả cuốn đã có*;
  - *Đã duyệt*: bạn đã xem, thông tin ổn. Nội dung giữ nguyên, chỉ đổi nhãn; LLM không ghi đè nữa;
  - *Đã sửa tay*: coi như bạn tự viết, cũng được bảo vệ khỏi LLM;
  - *Máy đoán* (chỉ hiện, không chọn được): cuốn chưa có tóm tắt.
  
  Đổi nhãn ghi luôn vào đầu file tóm tắt (`by:`, `reviewed: yes`), nên không mất khi Rescan. Ô này cũng có trong cửa sổ chi tiết sách, mục **Nguồn thông tin**;
- bấm **tên sách** hoặc **Mở** để mở cửa sổ chi tiết, sửa lĩnh vực, tag, tóm tắt (**Sửa thông tin**).

Bảng hiện 50 cuốn đầu; bấm **Xem thêm** để hiện tiếp. Tiêu đề bảng dính ở trên khi cuộn.

Việc hay làm:
- chọn **Chưa đầy đủ** để có danh sách sách cần tìm bản đủ;
- chọn **LLM viết** + **Chuyên sâu** để duyệt lại cấp độ LLM gán. Cuốn nào ổn thì đổi **Nguồn** sang *Đã duyệt*: cuốn đó rời khỏi danh sách đang lọc, nên danh sách còn lại là phần chưa duyệt.

## 5. Không gian lộ trình

![Không gian lộ trình](lib_flow/images/man-hinh/16-quan-tri-chinh-lo-trinh.png)

Bên trái chọn lộ trình, bên phải là **bảng kéo thả**:
- mỗi cấp độ một cột: Cơ bản / Trung cấp / Chuyên sâu / Chưa phân cấp;
- mỗi cuốn một thẻ;
- mũi tên chạy nối giữa các thẻ.

Có hai loại lộ trình:

| Loại | Sách trong lộ trình | Lưu ở |
|---|---|---|
| **Lộ trình riêng** (bạn tự tạo và đặt tên) | bạn tự chọn, từ bất kỳ lĩnh vực nào | `data/management/paths/custom/<tên>.md` |
| **Theo nhánh** (LLM đề xuất) | mọi cuốn có lĩnh vực chính thuộc nhánh đó | `data/management/paths/<nhánh>.md` |

### Tạo lộ trình riêng

1. Gõ tên vào ô **Tên lộ trình mới** → **Tạo**.
2. Gõ vào ô **Tìm sách để thêm vào lộ trình**: tên, tag hay nội dung, không cần gõ dấu.
3. Kéo một kết quả thả vào cột cấp độ muốn đặt. Hoặc bấm **+ Thêm** để giữ nguyên cấp độ hiện có của cuốn đó.

Cách khác: bấm một nhánh trong danh sách **Theo nhánh** (gõ vào ô **Lọc nhánh…** để tìm nhanh) → **Nhân bản thành lộ trình riêng**. Toàn bộ sách và mũi tên của nhánh được chép sang để bạn sửa tiếp.

### Thao tác trên bảng

| Muốn | Làm |
|---|---|
| Đổi cấp độ một cuốn | Kéo thẻ sang cột khác, hoặc rê chuột lên thẻ rồi bấm ‹ / › |
| Đổi thứ tự trong một cột | Kéo thẻ lên hoặc xuống. Vạch xanh cho biết chỗ sẽ thả |
| **Nhiều cột trong cùng một cấp** (học A rồi mới tới B, cùng là Trung cấp) | Gõ số vào ô **Cột** ở đầu làn (1–6): làn có thêm cột trống. Kéo sách vào từng cột. Hoặc thả thẻ vào ô **+** cuối làn để thêm một cột. Giảm số cột thì sách ở các cột bị bỏ dồn về cột cuối |
| Nối mũi tên A → B ("đọc A trước B") | Kéo từ **chấm tròn** bên phải thẻ A, thả lên thẻ B. Hoặc bấm chấm tròn của A rồi bấm thẻ B; Esc để huỷ |
| Xoá mũi tên | Bấm × trong **danh sách mũi tên** dưới bảng (xoá ngay), hoặc bấm vào mũi tên trên bảng rồi xác nhận |
| Bỏ một cuốn khỏi lộ trình riêng | Rê chuột lên thẻ, bấm ×. Các mũi tên nối với nó cũng bị bỏ |
| Xem chi tiết sách | Bấm vào thẻ |
| Đổi tên, ghi chú, xoá lộ trình riêng | Nút **Đổi tên** / **Xoá lộ trình** ở góc phải. Lộ trình bị xoá được chuyển vào `data/management/backup/deleted_paths/` |

**Làn và cột:** mỗi cấp độ là một làn (Cơ bản / Trung cấp / Chuyên sâu). Một làn có thể có 1–6 **cột** (Cột 1, Cột 2…) đọc từ trái sang phải; cột trống vẫn được giữ để bạn kéo sách vào. Nối mũi tên giữa hai cột để thể hiện thứ tự học trong cùng cấp. Số cột và vị trí từng cuốn là **của từng lộ trình**: cùng một cuốn có thể ở Cột 1 trong lộ trình này và Cột 3 trong lộ trình khác. Trang Roadmap vẽ đúng theo cột bạn xếp. Tất cả được lưu trong file `.md` của lộ trình (dòng `columns: trung_cap=3` ở đầu file và `- [cột 2] Tên sách`). Với lộ trình theo nhánh, xếp tay cũng đánh dấu nhánh là **đã chỉnh tay**.

**Mã viết tắt:** mỗi thẻ có một mã lấy từ chữ cái đầu của tên sách, ví dụ **LBH** = *Linux Basics for Hackers*, **BHB** = *Black Hat Bash*. Danh sách mũi tên ghi `LBH Linux Basics… → BHB Black Hat Bash` để dễ nhận ra. Rê chuột lên một dòng thì mũi tên đó sáng đỏ trên bảng.

Thẻ giữ nguyên chỗ khi bạn nối hay xoá mũi tên, và trang không tự cuộn. Cột *Chưa phân cấp* chỉ hiện khi có cuốn chưa có cấp độ.

**Đổi cấp độ là đổi cho chính cuốn sách**, ở mọi nơi: thẻ sách, bộ lọc, mọi lộ trình. Cấp mới được ghi vào file tóm tắt của cuốn đó. Cuốn đó cũng được đánh dấu **đã sửa tay**, nên LLM không ghi đè khi chạy lại **Viết tóm tắt**.

**Lộ trình theo nhánh:**
- Không thêm hay bỏ sách được, vì sách do lĩnh vực quyết định. Đổi cấp độ và nối mũi tên thì vẫn làm như trên.
- Badge cạnh tên nhánh:
  - **LLM đề xuất**: mũi tên do LLM tạo;
  - **đã chỉnh tay**: LLM không ghi đè, trừ khi bạn chọn "Ghi đè";
  - **chưa có lộ trình**: chưa chạy Tạo lộ trình học cho nhánh này.
- Nút **Cho LLM tạo lại nhánh này** viết lại cả nhánh. Nếu nhánh đang là bản chỉnh tay, trang hỏi lại trước.

App từ chối mũi tên khi:
- đã có mũi tên đó;
- nó tạo vòng lặp (A → B → A);
- cuốn đích đã có 3 mũi tên đi vào.

Mọi tài khoản đều xem được lộ trình riêng ở **Roadmap → Lộ trình riêng**.

Lộ trình bạn chỉnh tay trước khi đổi cây lĩnh vực ("Tấn công & kiểm thử xâm nhập") được tự chuyển thành lộ trình riêng *"Tấn công & kiểm thử xâm nhập (chỉnh tay trên cây lĩnh vực cũ)"*.

## 6. Các việc thường làm

### Làm đầy thư viện lần đầu

1. Đọc thử các tóm tắt đã có (trang Roadmap → **Lộ trình học**, hoặc mở các file trong `data/management/summaries/`). Cuốn nào sai thì sửa bằng **Sửa thông tin**. Thấy cùng một lỗi lặp lại ở nhiều cuốn thì sửa prompt trước.
2. **Viết tóm tắt**: Số cuốn `50`, không tick, bấm vài lượt (hoặc `0` để chạy hết một lần).
3. **Tạo lộ trình học**: Nhánh `Tất cả`.
4. Vào **Roadmap → Lộ trình học** xem từng nhánh; chỗ nào chưa hợp lý thì sửa ở **Không gian lộ trình**.

### Dựng một lộ trình của riêng bạn

1. **Không gian lộ trình** → gõ tên, ví dụ *Pentest từ con số 0* → **Tạo**.
2. Tìm và kéo sách vào từng cột cấp độ.
3. Kéo từ chấm tròn của cuốn nên đọc trước sang cuốn đọc sau.
4. Xem kết quả ở **Roadmap → Lộ trình riêng**.

### Thêm sách mới

1. Chép PDF/EPUB vào `BOOKS\adds\`.
2. Trang Quản trị → **F5** → thẻ **Xử lý sách mới** → **Xử lý N file**.
3. Xem `BOOKS\adds\_trung\` nếu có file bị coi là trùng.

### Một cuốn bị tóm tắt sai

- Sửa tay: mở cuốn đó → **Sửa thông tin** → **Lưu thay đổi**. Cuốn này từ nay được bảo vệ khỏi LLM.
- Hoặc cho LLM viết lại riêng cuốn đó (dòng lệnh, trong folder `READBOOK`):
  ```
  .venv\Scripts\python -m app summarize --book "Tên file bỏ đuôi" --force
  ```
  Rồi bấm **Quét lại** trên trang.

### Viết lại toàn bộ tóm tắt và lộ trình

Dùng khi đã sửa prompt và muốn áp dụng cho cả thư viện.

1. **Sao lưu trước**: thư mục `data/management/` hiện chưa được commit lên git, nên copy `data/management/summaries` và `data/management/paths` sang `data/management/backup/<ngày>/` (hoặc commit chúng).
2. **Viết tóm tắt**: Số cuốn `0`, **tick** *Viết lại cả cuốn đã có*. Khoảng 50–60 phút cho 281 cuốn với 3 song song.
3. Xong bước 2: **Tạo lộ trình học**, Nhánh `Tất cả`, không tick ghi đè.

Cuốn và nhánh bạn đã chỉnh tay được giữ nguyên ở cả hai bước.

### Sửa file `.md` bằng editor

Sửa `data/management/summaries/<tên>.md` hoặc `data/management/paths/<nhánh>.md`, lưu, rồi bấm **Quét lại thư mục**. Muốn LLM không ghi đè, đổi dòng `by: claude` thành `by: ban` ở đầu file.

## 7. Khi có lỗi

| Hiện tượng | Cách xử lý |
|------------|------------|
| *"Đang chạy …, hãy chờ xong"* | Đã có công cụ đang chạy. Chờ xong (xem Nhật ký) |
| Nhật ký báo hết quota, công cụ dừng | Chờ quota hồi, hoặc đổi LLM sang Codex / Gemini. Chạy lại đúng công cụ đó: cuốn đã xong được bỏ qua |
| Báo không tìm thấy lệnh `claude` | Cài và đăng nhập Claude Code CLI, hoặc đổi LLM |
| Thẻ Xử lý sách mới ghi *"Thư mục adds đang trống"* dù đã chép file | Bấm **F5** |
| Không thấy nhánh trong ô **Nhánh** của Tạo lộ trình học | Nhánh có dưới 2 cuốn đã có cấp độ: viết tóm tắt cho thêm cuốn trong nhánh |
| Thêm mũi tên bị báo lỗi | Xem các trường hợp bị từ chối ở mục 5 |
| Không thấy nút **Quản trị** | Chưa đăng nhập admin, hoặc server đang chạy code cũ: khởi động lại ([lib_start.md](lib_start.md) mục 4) |

## 8. Lệnh dòng lệnh tương ứng

Mỗi công cụ trên trang có một lệnh tương đương (chạy trong folder `READBOOK`). Chạy bằng lệnh thì trang Quản trị không hiện tiến độ, chỉ có log trong `logs/`.

| Công cụ | Lệnh |
|---------|------|
| Quét lại thư mục | `.venv\Scripts\python -m app sync` |
| Xử lý sách mới | `.venv\Scripts\python -m app ingest --jobs 3` |
| Viết tóm tắt | `.venv\Scripts\python -m app summarize --limit 50 --jobs 3` (thêm `--force` = viết lại cả cuốn đã có) |
| Tạo lộ trình học | `.venv\Scripts\python -m app paths` (thêm `--branch "Malware & Reverse Engineering/Malware Analysis"` cho một nhánh, `--force` để ghi đè) |

Đừng chạy lệnh LLM ở terminal cùng lúc với một công cụ trên trang Quản trị, vì hai lượt sẽ ghi chồng lên nhau. Chi tiết các tuỳ chọn: [guide_lib.md](guide_lib.md) mục 9 và 10.
