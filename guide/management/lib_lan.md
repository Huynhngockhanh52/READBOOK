# Chia sẻ thư viện trong mạng LAN

Trang này hướng dẫn cho **máy khác cùng mạng** (điện thoại, laptop của người nhà, đồng nghiệp…) vào được thư viện đang chạy trên máy bạn. Hướng dẫn cũng nói rủi ro cần biết và cách tắt lại.

Cách bật thư viện xem [lib_start.md](lib_start.md). Trang này coi như `KAHs_lib.bat` đã chạy được trên máy bạn.

## 1. Cách hoạt động

```
Máy khác (trình duyệt)  ──Wi-Fi/LAN──▶  Windows Firewall  ──▶  python.exe (KAHs_lib.bat) cổng 8765
```

Máy khác vào được khi cả 3 điều kiện sau đều đúng:

| Điều kiện | Kiểm tra ở đâu | Mặc định |
|-----------|----------------|----------|
| Server nghe trên mạng, không chỉ trên máy này | `host` trong `config/app.toml` | `"0.0.0.0"`: đã mở |
| Firewall cho kết nối vào cổng 8765 | Mục 3 | **Thường bị chặn**, nhất là khi Wi-Fi đang là *Public* |
| Hai máy thấy nhau trong mạng | Router / Wi-Fi | Wi-Fi công cộng hay chặn (*client isolation*) |

App không cần sửa gì: đăng nhập dùng cookie thường (không cần HTTPS), nên chạy được qua `http://<IP>:8765`.

## 2. Xem địa chỉ và loại mạng

1. Bật `KAHs_lib.bat`. Terminal in dòng **"Máy khác trong mạng LAN: http://…:8765"**. Đó là địa chỉ để gửi cho người khác.
   - Không thấy dòng này thì mở PowerShell, gõ `ipconfig` và lấy **IPv4 Address** của card Wi-Fi (hoặc Ethernet). Bỏ qua các card `VMware`, `vEthernet`, `VirtualBox`.
   - IP do router cấp nên **có thể đổi** sau mỗi lần kết nối lại Wi-Fi. Mỗi lần chia sẻ, xem lại dòng này.
2. Xem Windows đang coi mạng là loại nào. Mở PowerShell (không cần Admin):
   ```powershell
   Get-NetConnectionProfile | Select-Object InterfaceAlias, Name, NetworkCategory
   ```
   - `NetworkCategory` = **Private**: mạng tin cậy (nhà riêng). Thường chỉ cần cho phép Python một lần (mục 3, cách A).
   - `NetworkCategory` = **Public**: Windows chặn chặt hơn. Dùng cách A nếu đây là mạng nhà bạn, cách B nếu là mạng dùng chung.
3. Xem firewall đang chặn hay cho phép Python của thư viện. Thư viện phải **đang chạy** khi chạy lệnh này:
   ```powershell
   $py = (Get-Process -Id (Get-NetTCPConnection -LocalPort 8765 -State Listen | Select-Object -First 1).OwningProcess).Path
   Get-NetFirewallApplicationFilter | Where-Object { $_.Program -eq $py } | Get-NetFirewallRule | Format-Table DisplayName, Action, Profile, Enabled
   ```
   Có dòng `Block` + `Public` trong khi mạng đang là Public thì máy khác bị chặn. Khi luật Block và Allow cùng khớp, Windows luôn ưu tiên **Block**.

> Lệnh dùng `$py` (đường dẫn `python.exe` **đang giữ cổng 8765**), không ghi cứng đường dẫn. Lý do: mỗi máy cài Python ở chỗ khác nhau, và `.venv\Scripts\python.exe` chỉ là trình khởi chạy, process thật là `python.exe` của bản Python gốc.

## 3. Mở cho máy khác vào

Hai cách dưới cần **PowerShell chạy bằng quyền Admin**: bấm Start → gõ `PowerShell` → *Run as administrator*. Chỉ chọn **một** cách.

### Cách A: mạng nhà riêng, tin cậy được (khuyên dùng)

Đổi Wi-Fi sang **Private**:
```powershell
Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Private
```
Làm bằng giao diện cũng được: **Settings → Network & internet → Wi-Fi → (tên mạng) → Network profile type → Private network**. Dùng dây mạng thì đổi `"Wi-Fi"` thành tên card ở cột `InterfaceAlias` (mục 2), ví dụ `"Ethernet"`.

Sau đó:
- nếu bước 3 của mục 2 đã có dòng `Allow` + `Private` thì xong;
- nếu chưa có, lần sau bật `KAHs_lib.bat`, Windows sẽ hỏi quyền cho Python. Tick **Private networks** rồi bấm **Allow**.

### Cách B: mạng dùng chung (trường, công ty, quán), vẫn để Public

Chỉ mở đúng **cổng 8765**, chỉ cho máy **cùng mạng con**. Thư viện phải **đang chạy** để lệnh tìm ra `python.exe`:
```powershell
# 1. Đường dẫn python.exe đang chạy thư viện
$py = (Get-Process -Id (Get-NetTCPConnection -LocalPort 8765 -State Listen | Select-Object -First 1).OwningProcess).Path
$py

# 2. Tắt (không xoá) các luật đang chặn python.exe này
Get-NetFirewallApplicationFilter | Where-Object { $_.Program -eq $py } | Get-NetFirewallRule | Where-Object Action -eq Block | Disable-NetFirewallRule

# 3. Cho phép kết nối vào cổng 8765 từ các máy cùng mạng con
New-NetFirewallRule -DisplayName "KAHs library 8765" -Direction Inbound -Protocol TCP -LocalPort 8765 -RemoteAddress LocalSubnet -Action Allow -Profile Any
```

Từng lệnh làm gì:
- **Lệnh 2** không mở cửa cho mọi chương trình Python. Mặc định Windows vẫn chặn mọi kết nối vào; chỉ những gì lệnh 3 cho phép mới vào được.
- **Lệnh 3** chỉ áp dụng cho cổng 8765. `LocalSubnet` là các máy cùng mạng con với máy bạn, ví dụ mạng `192.168.1.x`. Máy ngoài Internet vẫn không vào được.
- Đổi `port` trong `config/app.toml` thì thay `8765` ở cả lệnh 1 và lệnh 3 bằng cổng mới.

Muốn chặt hơn thì ghi đúng dải mạng thay cho `LocalSubnet`, ví dụ `-RemoteAddress 192.168.1.0/24`. Khi đó luật **không** có tác dụng khi bạn mang máy sang một Wi-Fi khác có dải địa chỉ khác. Dải mạng tính từ `IPAddress` và `PrefixLength` của lệnh:
```powershell
Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias "Wi-Fi"
```

## 4. Kiểm tra từ máy khác

- **Điện thoại hoặc máy bất kỳ:** mở trình duyệt, vào địa chỉ ở mục 2 (ví dụ `http://192.168.1.20:8765`). Thấy màn hình đăng nhập là thông.
- **Máy Windows khác**, trong PowerShell:
  ```powershell
  Test-NetConnection 192.168.1.20 -Port 8765
  ```
  Kết quả `TcpTestSucceeded : True` là thông.

> Thử trên **chính máy chạy thư viện** không kiểm tra được firewall, vì kết nối từ máy tới chính nó không đi qua firewall. Phải thử từ một máy khác.

## 5. Người khác dùng thế nào

1. Mở địa chỉ bạn gửi.
2. Bấm **Đăng ký**, tự đặt tên và mật khẩu. Tài khoản mới luôn là **viewer** (chỉ xem).
3. Viewer được và không được làm gì:

   | Viewer được | Viewer không được |
   |-------------|-------------------|
   | Xem danh mục, bìa, tóm tắt, "học được gì", mục lục, lộ trình, Roadmap | Mở / tải file PDF, EPUB |
   | Tìm kiếm, lọc theo lĩnh vực, cấp độ | Sửa thông tin sách, lộ trình |
   | | Thấy trạng thái đọc, ghi chú, đánh dấu của admin |
   | | Vào trang Quản trị |

Chỉ có **một** tài khoản admin, là tài khoản của bạn. Không ai tự đăng ký thành admin được.

## 6. Rủi ro cần biết

- **Ai cùng mạng cũng vào được trang đăng nhập và tự đăng ký viewer**, không chỉ người bạn gửi link. Họ chỉ xem được (mục 5). Trên mạng dùng chung, chỉ bật thư viện khi đang cần chia sẻ.
- **Thư viện chạy HTTP, không mã hoá.** Đăng nhập **admin từ máy khác** qua Wi-Fi dùng chung thì mật khẩu đi trên mạng ở dạng đọc được. Làm việc quản trị ngay trên máy chạy thư viện (`http://127.0.0.1:8765`), hoặc chỉ đăng nhập admin từ xa trong mạng nhà.
- **Luật ở cách B áp dụng cho mọi mạng** (`-Profile Any`). Mang laptop ra quán mà vẫn bật thư viện thì người cùng quán cũng vào được trang đăng nhập. Muốn tránh, dùng dải mạng cụ thể (cuối mục 3) hoặc tắt luật khi không dùng (mục 7).
- **Khi `KAHs_lib.bat` đã đóng**, cổng 8765 không có gì nghe, nên luật firewall không mở ra gì cả.

## 7. Tắt chia sẻ

Từ nhẹ tới triệt để:

| Muốn | Làm | Cần Admin? |
|------|-----|------------|
| Tạm thời không ai vào được | Đóng cửa sổ `KAHs_lib.bat` | Không |
| Chỉ dùng trên máy này, lâu dài | Sửa `host = "127.0.0.1"` trong `config/app.toml`, rồi khởi động lại thư viện | Không |
| Tắt luật firewall của cách B, để sau bật lại | `Disable-NetFirewallRule -DisplayName "KAHs library 8765"`<br>Bật lại: `Enable-NetFirewallRule -DisplayName "KAHs library 8765"` | Có |
| Trả firewall về như trước cách B | Xem lệnh ngay dưới bảng | Có |
| Trả mạng về Public (hoàn tác cách A) | `Set-NetConnectionProfile -InterfaceAlias "Wi-Fi" -NetworkCategory Public` | Có |

Trả firewall về như trước cách B. Thư viện phải **đang chạy** để tìm `$py`:
```powershell
Remove-NetFirewallRule -DisplayName "KAHs library 8765"
$py = (Get-Process -Id (Get-NetTCPConnection -LocalPort 8765 -State Listen | Select-Object -First 1).OwningProcess).Path
Get-NetFirewallApplicationFilter | Where-Object { $_.Program -eq $py } | Get-NetFirewallRule | Where-Object Action -eq Block | Enable-NetFirewallRule
```

Làm bằng giao diện: `Win + R` → gõ `wf.msc` → **Inbound Rules**.
- Luật **"KAHs library 8765"**: chuột phải → *Disable Rule* hoặc *Delete*.
- Luật **python.exe** có biểu tượng cấm màu đỏ: chuột phải → *Enable Rule* để chặn lại.

## 8. Lỗi thường gặp

| Hiện tượng | Nguyên nhân hay gặp | Cách xử lý |
|------------|---------------------|------------|
| Máy khác quay mãi rồi báo *"took too long to respond"* | Firewall chặn | Mục 2 bước 3, rồi mục 3 |
| Máy khác báo *"refused to connect"* | Thư viện chưa bật, sai cổng, hoặc `host = "127.0.0.1"` | Bật `KAHs_lib.bat`; xem `host`, `port` trong `config/app.toml` |
| Hôm qua vào được, hôm nay không | IP máy bạn đã đổi | Xem lại dòng *"Máy khác trong mạng LAN"* trong terminal |
| Đã mở firewall mà vẫn không vào được, `Test-NetConnection` báo `False` | Wi-Fi bật *client isolation* (hay gặp ở Wi-Fi khách, quán, trường) hoặc hai máy ở hai mạng khác nhau (Wi-Fi 2.4 GHz/5 GHz tách mạng, mạng khách) | Cho hai máy vào cùng một mạng chính; tắt *AP/client isolation* trong trang quản trị router (nếu được) |
| Lệnh tìm `$py` báo lỗi | Thư viện chưa chạy, hoặc chạy ở cổng khác | Bật `KAHs_lib.bat`; đổi `8765` thành cổng trong `config/app.toml` |
| Lệnh `Set-NetConnectionProfile`, `New-NetFirewallRule` báo *Access is denied* | PowerShell không chạy bằng quyền Admin | Mở lại bằng *Run as administrator* |
| Vào được nhưng không đăng nhập được | Chưa có tài khoản | Bấm **Đăng ký** để tạo tài khoản viewer |
