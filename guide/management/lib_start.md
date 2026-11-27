# Khởi chạy thư viện sách

Trang này chỉ nói cách **bật, tắt và khởi động lại** thư viện. Cách dùng giao diện xem [guide_lib.md](guide_lib.md); thao tác trên trang Quản trị xem [lib_admin.md](lib_admin.md).

## 1. Cần có

| Thứ | Dùng để | Bắt buộc? |
|-----|---------|-----------|
| Windows, Python 3.12 trong `PATH` | Lần đầu tạo `.venv` | Có (chỉ lần đầu) |
| Internet | Lần đầu cài `requirements.txt` | Có (chỉ lần đầu) |
| Sách trong `READBOOK\BOOKS\` | Nội dung thư viện | Có |
| Claude Code CLI đã đăng nhập (`claude` chạy được trong terminal) | Các công cụ LLM: viết tóm tắt, tạo lộ trình, xử lý sách mới | Chỉ khi dùng LLM. Có thể thay bằng Codex CLI hoặc Gemini API |

## 2. Lần đầu tiên

1. Double-click `READBOOK\KAHs_lib.bat`.
   - Terminal báo *"Lan dau chay: dang cai dat moi truong…"*: file `.bat` đang tạo `READBOOK\.venv` và cài thư viện Python. Chờ đến khi xong.
2. Nếu terminal in dòng **"CHÚ Ý: chưa có tài khoản admin"**:
   - đóng cửa sổ;
   - mở terminal trong folder `READBOOK` và chạy:
     ```
     .venv\Scripts\python -m app set-admin admin
     ```
     Lệnh hỏi mật khẩu mới (gõ không hiện chữ). Mật khẩu chỉ được lưu dạng mã băm trong database, không nằm trong file nào khác.
   - double-click `KAHs_lib.bat` lần nữa.
3. Windows Firewall hỏi quyền cho Python: chọn **Private network** nếu muốn máy khác trong nhà vào được.

## 3. Mỗi lần dùng

1. Double-click `KAHs_lib.bat`. Terminal lần lượt in:

   | Dòng | Nghĩa |
   |------|-------|
   | `Đang chuẩn bị thư viện…` | Quét `BOOKS`, tạo ảnh bìa cho sách mới, đọc mục lục, nhập các file `.md` trong `data/management/summaries` và `data/management/paths` |
   | `Thư viện: http://127.0.0.1:8765  (đóng cửa sổ này để tắt)` | Server đã sẵn sàng |
   | `Máy khác trong mạng LAN: http://192.168.x.x:8765` | Địa chỉ cho điện thoại, máy khác cùng Wi-Fi |

2. Trình duyệt tự mở trang. Nếu không, tự mở `http://127.0.0.1:8765`.
3. Đăng nhập `admin`. Thấy badge **Admin** cạnh tên và nút **Quản trị** trên header là đúng.

> Cửa sổ terminal **phải để mở** suốt lúc dùng. Thu nhỏ được, nhưng đóng là thư viện tắt.

## 4. Tắt và khởi động lại

- **Tắt:** đóng cửa sổ terminal của `KAHs_lib.bat`. Nếu một công cụ trên trang Quản trị đang chạy, nó cũng dừng theo.
- **Khởi động lại:** tắt rồi double-click `KAHs_lib.bat` lần nữa.

Cần khởi động lại khi:
- code của thư viện vừa được sửa (ví dụ sau khi Claude cập nhật tính năng). Server cũ vẫn chạy code cũ cho tới khi tắt;
- sửa `config/app.toml`.

Không cần khởi động lại khi thêm sách hay sửa file `.md`: bấm **Quét lại** (nút ⟳ trên header) là đủ.

**Double-click khi thư viện đang chạy** thì terminal mới chỉ báo *"Thư viện đang chạy sẵn ở …, mở trình duyệt…"*, mở thêm một tab rồi tự đóng. Nó **không** khởi động lại server cũ.

**Không tìm thấy cửa sổ cũ** (bị ẩn, hoặc chạy từ một terminal khác): mở PowerShell, xem process nào giữ cổng 8765:
```powershell
Get-NetTCPConnection -LocalPort 8765 -State Listen | ForEach-Object { Get-Process -Id $_.OwningProcess }
```
Cột `Id` là số process. Chắc chắn đó là `python` của thư viện thì tắt bằng `Stop-Process -Id <Id>`, rồi chạy lại `KAHs_lib.bat`.

## 5. Vào từ máy khác trong mạng LAN

> Hướng dẫn đầy đủ (firewall, mạng Public/Private, rủi ro, cách tắt): [lib_lan.md](lib_lan.md).

1. Dùng địa chỉ terminal in ra ở dòng *"Máy khác trong mạng LAN"*.
2. Hai máy phải cùng mạng; firewall phải cho phép Python trên Private network (mục 2).
3. Người khác tự bấm **Đăng ký** để có tài khoản **chỉ xem**: thấy danh mục, tóm tắt, lộ trình, nhưng không mở được file sách và không vào được trang Quản trị.

Chỉ muốn dùng trên máy này: sửa `host = "127.0.0.1"` trong `config/app.toml`, rồi khởi động lại.

## 6. Chạy bằng dòng lệnh

Cần chạy `KAHs_lib.bat` ít nhất một lần trước: lần đầu nó ghi `.venv\Lib\site-packageseadbook.pth` để Python của `.venv` tìm thấy code trong `src/code`.

Trong folder `READBOOK`:

```
.venv\Scripts\python -m app serve               # như KAHs_lib.bat
.venv\Scripts\python -m app serve --no-browser  # không tự mở trình duyệt
.venv\Scripts\python -m app --help              # danh sách lệnh: sync, summarize, paths, ingest, set-admin, ...
```

## 7. Cấu hình: `config/app.toml`

| Khoá | Mặc định | Ý nghĩa |
|------|----------|---------|
| `sources_dir` | `"BOOKS"` | Thư mục sách (tính từ `READBOOK`) |
| `data_dir` | `"data/management"` | Database (cả tài khoản), ảnh bìa, file tóm tắt và lộ trình |
| `translate_dir` | `"data"` | Thư mục các cuốn dịch `data/<năm>/<tên>/` (trang Translate) |
| `host` | `"0.0.0.0"` | `0.0.0.0` = mở cho LAN; `127.0.0.1` = chỉ máy này |
| `port` | `8765` | Đổi khi cổng bị app khác chiếm |

## 8. Lỗi khi khởi chạy

| Hiện tượng | Cách xử lý |
|------------|------------|
| Lần đầu báo `'python' is not recognized` | Cài Python 3.12, tick **Add python.exe to PATH**, chạy lại `.bat` |
| Lần đầu báo lỗi khi `pip install` | Kiểm tra internet. Xoá thư mục `READBOOK\.venv` (vào Recycle Bin) rồi chạy lại `.bat` |
| Terminal hiện *"Co loi xay ra…"* rồi dừng | Chụp màn hình cửa sổ đó gửi Claude |
| Double-click chỉ mở tab mới, giao diện vẫn là bản cũ | Server cũ còn chạy: xem mục 4 |
| Cổng 8765 bị một app khác chiếm | Đổi `port` trong `config/app.toml` (vd `8770`) |
| Trang báo *"Không tải được thư viện"* | Cửa sổ terminal đã bị đóng: chạy lại `.bat` |
| Không đăng nhập được admin | Đặt lại mật khẩu bằng `set-admin admin` (mục 2) |
| Máy khác không vào được | Xem [lib_lan.md](lib_lan.md): firewall, mạng Public/Private, cùng mạng |
