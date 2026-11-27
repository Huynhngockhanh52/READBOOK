# Guide: thư viện sách (chức năng Management)

Guide này dành cho việc **sử dụng** thư viện. Muốn hiểu code (từng file, từng hàm, luồng chạy), xem [lib_flow/](lib_flow/README.md).

Hai hướng dẫn từng bước:
- [lib_start.md](lib_start.md): bật, tắt, khởi động lại, lần đầu cài đặt, lỗi khi khởi chạy;
- [lib_admin.md](lib_admin.md): thao tác trên trang Quản trị và các việc thường làm (thêm sách, viết tóm tắt, chỉnh lộ trình).

## 1. Start / Stop

- **Start:** double-click `READBOOK\KAHs_lib.bat`.
  - Lần đầu, file này tạo `READBOOK\.venv` và cài `requirements.txt` (cần internet, chỉ một lần).
  - Terminal in ra 2 địa chỉ: `http://127.0.0.1:8765` cho máy này và `http://<IP>:8765` cho máy khác trong mạng LAN.
  - Browser tự mở trang.
- **Stop:** đóng cửa sổ terminal.
- Lần đầu cho máy khác vào, Windows Firewall có thể hỏi; chọn cho phép trên **Private network**.

## 2. Tài khoản

![Login](lib_flow/images/man-hinh/00-dang-nhap.png)

| Tài khoản | Được làm |
|-----------|----------|
| **admin** (chỉ một, của bạn) | Mọi chức năng: mở PDF/EPUB, status đọc, note, sửa lĩnh vực/tag/summary/cấp độ, rescan, trang **Quản trị** (chạy tool, chỉnh lộ trình học) |
| **viewer** (ai cũng tự Đăng ký được) | Chỉ xem: cover, lĩnh vực, tag, summary, "học được gì", mục lục, số trang, Roadmap và lộ trình học. **Không** mở được sách, không sửa gì, không thấy status và note của admin |

- Đăng xuất: icon cạnh tên tài khoản ở góc phải header.
- Đổi mật khẩu admin (chạy trong folder READBOOK):
  ```
  .venv\Scripts\python -m app set-admin admin
  ```
  Lệnh sẽ hỏi mật khẩu mới. Mật khẩu chỉ được lưu dạng mã băm trong database.

## 3. Giao diện tổng quan

![Home](lib_flow/images/man-hinh/01-trang-chu.png)

| Vùng | Chức năng |
|------|-----------|
| **Header** | Chuyển trang **Thư viện / Roadmap / Quản trị** (Quản trị chỉ admin thấy), ô **Search**, nút **Dark/Light mode**, nút **Rescan** (⟳, chỉ admin), tên tài khoản |
| **Danh mục** (2 hàng) | Hàng trên: **Tất cả** và 5 nhóm (Cybersecurity, Cryptography & Blockchain, Artificial Intelligence, Infrastructure & Software, Foundations & Interdisciplinary), mỗi nhóm có số cuốn. Bấm một nhóm để xem cả nhóm; hàng dưới hiện các lĩnh vực lớn của nhóm đó. Không cần cuộn ngang. Lĩnh vực chưa có sách thì không hiện |
| **Số liệu** | Ba khung:<br>- tổng số cuốn, kèm thanh tỷ lệ cuốn có tóm tắt và số PDF/EPUB;<br>- thanh **Cấp độ** (Cơ bản / Trung cấp / Chuyên sâu);<br>- thanh **Tiến độ đọc** (chỉ admin).<br>Bấm một đoạn của thanh, hoặc một dòng chú thích, để lọc theo cấp độ hay trạng thái; bấm lại để bỏ lọc. Số liệu luôn tính trên những cuốn đang hiện |
| **Overview** | Ở tab *Tất cả*: các lĩnh vực xếp theo 5 nhóm, mỗi lĩnh vực là một ô kèm vài cover mẫu. Bấm **tên nhóm** để thu gọn / mở nhóm đó (dòng tên nhóm ghi số lĩnh vực và số cuốn) |
| **Thu gọn / Mở rộng** | Nút ở góc phải phần đầu trang: ẩn số liệu và các ô lĩnh vực để danh sách sách lên ngay dưới tiêu đề; bấm **Mở rộng** để hiện lại. Trình duyệt nhớ lựa chọn này và các nhóm đã thu gọn |
| **Toolbar** | Filter (định dạng, cấp độ, status, quick filter), sort, list/grid view |
| **Cards** | Mỗi cuốn một card: viền màu theo lĩnh vực, cover, mã lĩnh vực, badge PDF/EPUB, **cấp độ** (Cơ bản / Trung cấp / Chuyên sâu), title, summary ngắn, tag, năm |

## 4. Duyệt, search, filter

![Chọn lĩnh vực](lib_flow/images/man-hinh/02-chon-linh-vuc.png)

- **Duyệt:** click tab → chip lĩnh vực con (cấp 2) → chip cấp 3. Breadcrumb trên tiêu đề click được để quay lên.
- **Search:** phím `/`. Không cần gõ dấu (`mat ma` ra "mật mã"). Tìm trong title, tag, summary, note.
- **Filter cấp độ:** Cơ bản / Trung cấp / Chuyên sâu / Chưa phân cấp.
- **Quick filter:** *Chưa có tóm tắt*, *Lĩnh vực chưa duyệt*.
- **Đánh dấu** (chỉ admin): Yêu thích / Quan trọng / Chú ý / Xem thêm / Chưa đầy đủ / Chưa đánh dấu, mỗi mục kèm số cuốn.
- **Nguồn** (chỉ admin, mặc định *Mọi nguồn*), mỗi mục kèm số cuốn:
  - *Đã sửa tay*: bạn đã sửa lĩnh vực, cấp độ, tag hay tóm tắt. LLM không ghi đè;
  - *Đã duyệt*: LLM viết, bạn đã xem và thấy ổn. LLM cũng không ghi đè;
  - *LLM viết*: LLM viết, chưa duyệt. Chạy lại **Viết tóm tắt** có tick *Viết lại* thì có thể bị viết lại;
  - *Máy đoán*: chưa có tóm tắt, lĩnh vực đoán từ tên sách.
- **List / Grid view:** 2 icon cuối toolbar.

![Grid view](lib_flow/images/man-hinh/08-luoi-bia.png)

## 5. Chi tiết sách: summary, thông tin, mục lục

![Book dialog](lib_flow/images/man-hinh/03-chi-tiet-sach.png)

Click một card để mở dialog:
- **Cột trái:** cover. Với admin còn có:
  - nút **Mở PDF / Mở EPUB** (mở bằng app mặc định của Windows);
  - **Trạng thái** đọc và **Đánh dấu**;
  - **Nguồn thông tin**: ô chọn *LLM viết* / *Đã duyệt* / *Đã sửa tay*, lưu ngay khi chọn. Xem xong thấy thông tin ổn thì chọn *Đã duyệt*; muốn cho LLM viết lại thì chọn *LLM viết*. Cuốn chưa có tóm tắt hiện *Máy đoán*.
- **Cột phải:**
  - lĩnh vực (click để lọc) và tag;
  - **Sách nói về**;
  - **Đọc xong, bạn sẽ học được**: gạch đầu dòng; dòng "Nên biết trước" là kiến thức nền cần có;
  - **Thông tin sách**: năm xuất bản, số trang, định dạng và dung lượng, cấp độ;
  - **Mục lục**: chia theo cấp như sách in: **Part → Chương → mục**. Mỗi Part là một dải màu có số La Mã; mỗi chương có ô số thứ tự và số mục con; bấm vào chương để mở các mục bên trong. Nút "Mở tất cả" / "Thu gọn tất cả" ở góc phải. Số trang ở bên phải;
  - note của admin.

![Mục lục](lib_flow/images/man-hinh/03b-muc-luc.png)

![Mục lục phân cấp Part → Chương](lib_flow/images/man-hinh/03c-muc-luc-phan-cap.png)

Viewer thấy cùng nội dung nhưng không có nút mở file, status và note:

![Viewer](lib_flow/images/man-hinh/14-viewer-chi-tiet.png)

## 6. Status, note, edit (admin)

- **Status:** Chưa đọc / Đang đọc / Đã đọc, được save ngay.
- **Note:** viết rồi bấm **Lưu ghi chú**.
- **Đánh dấu:** 5 nút bật/tắt dưới Trạng thái, một cuốn có thể mang nhiều dấu:
  - **Yêu thích**, **Quan trọng**, **Chú ý**, **Xem thêm**: tuỳ bạn dùng để sắp việc đọc;
  - **Chưa đầy đủ**: file sách còn thiếu (bản đọc sớm MEAP, thiếu chương…) cần tìm bản đủ để thay. Những file có "(chưa xong)" trong tên được tự gắn dấu này khi nâng cấp.
  - Dấu hiện thành biểu tượng nhỏ trên thẻ sách và lọc được ở thanh lọc. Dấu là dữ liệu riêng của admin như trạng thái và ghi chú: viewer không thấy; `export-meta` sao lưu cả dấu. Đánh dấu không làm cuốn sách thành "đã sửa tay".
- **Sửa thông tin:** chọn tối đa 5 lĩnh vực, cấp độ, tag, summary, "học được gì" (mỗi ý một dòng, bắt đầu bằng `- `). Khi save, nội dung được ghi luôn vào file `data/management/summaries/<tên sách>.md`.

![Edit](lib_flow/images/man-hinh/05-sua-thong-tin.png)

## 7. Roadmap

Bấm **Roadmap** trên header.

- **Sơ đồ:** cây toàn thư viện: lĩnh vực → nhánh con → cover sách.
  - Con số là số cuốn; với admin là "đã đọc/tổng".
  - Click tên nhánh để mở danh sách, click cover để mở chi tiết.
  - Chọn một tab để chỉ xem nhánh đó.

![Roadmap sơ đồ](lib_flow/images/man-hinh/11-roadmap-so-do.png)

- **Lộ trình học:** với lĩnh vực đang chọn ở tab, mỗi nhánh con là một sơ đồ:
  - cột là cấp độ **Cơ bản → Trung cấp → Chuyên sâu**;
  - **mũi tên chạy** nối từ cuốn nên đọc trước sang cuốn đọc sau; rê chuột lên mũi tên để xem lý do;
  - rê chuột (hoặc Tab tới) một cuốn: cả chuỗi đọc trước và đọc sau sáng lên, phần còn lại mờ đi;
  - nhãn "LLM đề xuất" hoặc "đã chỉnh tay" cho biết ai nối lộ trình;
  - cuốn chưa có summary gom vào dòng *Chưa phân cấp* (bấm để mở danh sách).
- **Lộ trình riêng:** các lộ trình admin tự dựng ở trang Quản trị, lấy sách từ nhiều lĩnh vực, vẽ cùng kiểu sơ đồ.

![Roadmap lộ trình](lib_flow/images/man-hinh/13-roadmap-lo-trinh.png)

![Rê chuột lên một cuốn](lib_flow/images/man-hinh/13b-lo-trinh-hover.png)

## 8. Trang Quản trị (admin)

Bấm **Quản trị** trên header. Trang có 3 thẻ: **Công cụ**, **Quản lý sách** (bảng mọi cuốn, lọc theo đánh dấu / nguồn / cấp độ / trạng thái, sửa nhanh trên từng dòng), **Không gian lộ trình**. Hướng dẫn từng bước: [lib_admin.md](lib_admin.md).

![Quản trị: quản lý sách](lib_flow/images/man-hinh/17-quan-tri-quan-ly-sach.png)

**Công cụ**: chạy ngay trên web, không cần mở terminal. Hàng **LLM** chọn Claude CLI / Codex CLI / Gemini API và số cuốn gọi song song.

| Thẻ | Làm gì |
|-----|--------|
| **Quét lại thư mục** | Như nút ⟳: đọc lại `BOOKS`, cover, mục lục, nhập file `.md` bạn sửa ngoài app |
| **Xử lý sách mới** | Sách trong `BOOKS\adds`: đặt tên, chuyển vào `BOOKS`, LLM gán lĩnh vực, tag, cấp độ, viết summary, nối vào lộ trình (mục 10) |
| **Viết tóm tắt** | Như lệnh `summarize`: chọn số cuốn (0 = tất cả cuốn còn thiếu), có thể viết lại cả cuốn đã có |
| **Tạo lộ trình học** | Như lệnh `paths`: tất cả nhánh hoặc một nhánh; tick "Ghi đè" để viết lại cả nhánh bạn đã chỉnh tay |

![Quản trị: công cụ](lib_flow/images/man-hinh/15-quan-tri-cong-cu.png)

**Nhật ký**: mỗi lần chỉ chạy một công cụ; khung này hiện từng dòng tiến độ. Nút **Dừng** ở góc phải: không bắt đầu cuốn/nhánh mới, các lượt đang gọi LLM chạy nốt và được lưu rồi dừng. Chạy xong hoặc dừng xong, trang tự tải lại dữ liệu.

**Không gian lộ trình**: bảng kéo thả, mỗi cấp độ một cột.
- **Lộ trình riêng:** đặt tên rồi **Tạo**, tìm sách từ bất kỳ lĩnh vực nào để kéo vào. Hoặc **Nhân bản** lộ trình của một nhánh rồi sửa tiếp.
- **Kéo thẻ sang cột khác** để đổi cấp độ của cuốn sách. Cấp mới áp dụng ở mọi nơi, và cuốn đó được đánh dấu đã sửa tay.
- **Nhiều cột trong cùng cấp:** gõ số vào ô **Cột** ở đầu làn (hoặc thả thẻ vào ô **+**) rồi kéo sách vào Cột 1, Cột 2…: học A rồi mới tới B dù cùng cấp.
- **Kéo từ chấm tròn** của cuốn A sang cuốn B để nối A → B. Bấm vào mũi tên, hoặc × trong danh sách mũi tên, để xoá.
- Lộ trình theo nhánh vẫn sửa được ở đây. Lần chạy "Tạo lộ trình học" sau không ghi đè nhánh bạn đã sửa, trừ khi chọn "Ghi đè".

Chi tiết từng bước: [lib_admin.md](lib_admin.md) mục 5.

![Quản trị: không gian lộ trình](lib_flow/images/man-hinh/16-quan-tri-chinh-lo-trinh.png)

## 9. Viết summary và lộ trình bằng LLM (admin)

Chạy trong folder READBOOK:

```
.venv\Scripts\python -m app summarize                # 30 cuốn chưa có summary (Claude CLI, claude -p)
.venv\Scripts\python -m app summarize --limit 0      # tất cả cuốn còn thiếu
.venv\Scripts\python -m app summarize --model codex  # dùng Codex CLI
.venv\Scripts\python -m app summarize --api          # dùng API (Gemini, key trong config/env.py)
.venv\Scripts\python -m app summarize --jobs 3       # 3 cuốn song song
.venv\Scripts\python -m app summarize --book "Tên file bỏ đuôi" --force   # viết lại một cuốn
```

- Mỗi cuốn mất khoảng 50 giây và được lưu thành một file `data/management/summaries/<tên sách>.md`. Mở file đó bằng editor để đọc hay sửa; sửa xong bấm **Rescan** là web cập nhật.
- Log mỗi lần chạy nằm ở `logs/slib.log`.
- Hết quota: lệnh dừng và báo lý do; chạy lại đúng lệnh đó sau, cuốn đã xong sẽ được bỏ qua.
- Cuốn bạn đã tự sửa trên web không bao giờ bị ghi đè. Nếu cuốn đó còn trống tóm tắt, LLM chỉ điền phần trống (tóm tắt, học được gì, tag) và giữ nguyên lĩnh vực, cấp độ bạn đã đặt.
- Prompt nằm ở `src/instructions/book_summary.md`.

**Lộ trình học** (nối các cuốn đã có cấp độ trong từng nhánh):

```
.venv\Scripts\python -m app paths                                   # mọi nhánh có ít nhất 2 cuốn đã có cấp độ
.venv\Scripts\python -m app paths --branch "Malware & Reverse Engineering/Malware Analysis"   # một nhánh
.venv\Scripts\python -m app paths --force                           # ghi đè cả nhánh bạn đã chỉnh tay
```

- Mỗi nhánh mất khoảng 10 giây và được lưu thành `data/management/paths/<nhánh>.md`. Sửa file đó bằng editor rồi bấm **Rescan** cũng được.
- Log ở `logs/spath.log`. Prompt ở `src/instructions/book_path.md`.
- Viết thêm summary thì chạy lại `paths` để các cuốn mới được nối vào.

## 10. Thêm sách mới

**Cách tự động (nên dùng):**
1. Copy file PDF/EPUB vào `READBOOK\BOOKS\adds\`. Tên gì cũng được.
2. Vào **Quản trị** → **Xử lý sách mới**, hoặc chạy `.venv\Scripts\python -m app ingest`.

Pipeline sẽ:
1. đặt tên `Tên sách (Năm).pdf` từ metadata của file (năm lấy từ dòng ©), bỏ rác kiểu `(z-lib.org)`, `_`;
2. file đã có trong thư viện thì chuyển sang `BOOKS\adds\_trung\` (không xoá gì); cùng tên khác định dạng thì giữ thành cặp PDF + EPUB;
3. chuyển vào `BOOKS`, tạo cover, mục lục;
4. LLM gán lĩnh vực, tag, cấp độ, viết summary;
5. nối sách mới vào lộ trình học của nhánh.

Tuỳ chọn dòng lệnh: `--no-llm` (chỉ bước 1–3), `--jobs 3`, `--model codex`, `--api`. Chi tiết code: [lib_flow/14-sach-moi-tu-dong.md](lib_flow/14-sach-moi-tu-dong.md).

**Cách thủ công:** copy thẳng vào `BOOKS\` với tên `Tên sách (năm).pdf`, bấm **Rescan**, rồi chạy `summarize` và `paths`.

> Rename một file đã có summary thì app coi đó là cuốn mới. Muốn giữ summary, rename cả file `.md` trong `data/management/summaries/` cho khớp tên mới.

## 11. Lĩnh vực, backup, cấu hình

- **Thêm lĩnh vực:** sửa `data/management/taxonomy.txt` (mỗi cấp thụt 2 dấu cách, tối đa 3 cấp; dòng `[Tên nhóm]` gom các lĩnh vực lớn thành một nhóm tab) rồi Rescan. Lĩnh vực chưa có sách bị ẩn trên giao diện nhưng LLM vẫn chọn được khi tóm tắt sách mới.
- **Đổi tên, xoá, chuyển lĩnh vực đang có sách:** Rescan không làm được. Sửa `taxonomy.txt` và `data/management/taxonomy_map.txt`, chạy `.venv\Scripts\python -m app retaxonomy` để xem trước, rồi thêm `--apply` (có sao lưu). Chi tiết: [lib_flow/04-linh-vuc.md](lib_flow/04-linh-vuc.md).
- **Cấu hình:** `config/app.toml`: thư mục sách, `host` (`0.0.0.0` = mở LAN, `127.0.0.1` = chỉ máy này), `port`.
- **Backup:**
  - Toàn bộ summary và lộ trình nằm trong `data/management/summaries/` và `data/management/paths/`. Hai thư mục này không bị `.gitignore` loại trừ, nhưng phải commit thì git mới giữ.
  - Status và note thì export thêm:
    ```
    .venv\Scripts\python -m app export-meta data\management\backup\thu-vien.json
    ```
  - Restore: `import-meta <file>`.

## 12. Troubleshooting

| Hiện tượng | Cách xử lý |
|------------|------------|
| Trang hiện lại màn hình đăng nhập | Phiên đã hết hạn (30 ngày) hoặc server vừa restart: đăng nhập lại |
| "Không tải được thư viện" | Cửa sổ terminal đã đóng: chạy lại `KAHs_lib.bat` |
| Máy khác không vào được | Kiểm tra `host = "0.0.0.0"` trong `config/app.toml`, firewall cho phép Python, hai máy cùng mạng. Từng bước: [lib_lan.md](lib_lan.md) |
| `summarize` báo không tìm thấy lệnh `claude` | Cài và đăng nhập Claude Code CLI, hoặc dùng `--model codex` / `--api` |
| Bấm **Mở PDF** báo không thấy file | File đã bị rename hoặc xoá khỏi `BOOKS`: Rescan |
| Không thấy nút **Quản trị** hoặc mũi tên lộ trình sau khi cập nhật code | Server cũ còn chạy: đóng cửa sổ `KAHs_lib.bat` rồi mở lại |
| Nhánh không có mũi tên | Cần ít nhất 2 cuốn đã có cấp độ: chạy **Viết tóm tắt**, rồi **Tạo lộ trình học** |
| "Đang chạy …, hãy chờ xong" | Mỗi lần chỉ chạy một công cụ; xem khung Nhật ký trên trang Quản trị |
