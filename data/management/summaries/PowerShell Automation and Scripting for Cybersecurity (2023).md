---
stem: PowerShell Automation and Scripting for Cybersecurity (2023)
by: claude
model: non-claude
date: 2026-11-14 00:38
---

# PowerShell Automation and Scripting for Cybersecurity (2023)

## Lĩnh vực
- Operating Systems & Administration/Windows Server & PowerShell
- Offensive Security/Penetration Testing/Active Directory Attacks
- Defensive Security/Security Operations/Threat Hunting & Detection Engineering
- Application & Cloud Security/Cloud Security/Azure Security
- Offensive Security/Penetration Testing/Offensive Scripting

## Cấp độ
Trung cấp

## Tag
PowerShell Remoting, Script Block Logging, WMI/CIM, COM hijacking, Entra ID, Password spraying, JEA, AMSI

## Sách nói về
Sách thực hành về PowerShell trong an ninh mạng, viết cho cả red team lẫn blue team trên môi trường Windows. Phần 1 dạy nền tảng: lịch sử và các phiên bản PowerShell, execution policy, biến, toán tử, cấu trúc điều khiển, profile, PSDrive và cách viết code dùng lại được. Tiếp theo là PowerShell Remoting cùng các vấn đề xác thực, rồi cách cấu hình event logging để giám sát và phát hiện.

Phần 2 đi sâu vào truy cập hệ thống qua Registry, Windows API, .NET, COM và WMI/CIM, kể cả chạy PowerShell mà không cần powershell.exe. Sau đó sách trình bày tấn công và cách giảm thiểu trên Active Directory và Azure AD/Entra ID, kết thúc bằng hai cookbook cho red team và blue team. Mục lục trích ở trên dừng ở chương 9; bản đầy đủ còn phần bảo vệ PowerShell bằng JEA, AppLocker, code signing và AMSI.

## Đọc xong, bạn sẽ học được
- Biết cách viết script PowerShell dùng lại được và cấu hình PowerShell Remoting an toàn bằng endpoint (session configuration).
- Biết cách bật Script Block Logging, Module Logging và transcription, rồi đọc event log để tìm hoạt động PowerShell đáng ngờ.
- Hiểu cách kẻ tấn công dùng PowerShell để truy cập Registry, Windows API, .NET, COM và WMI, và cách chạy mã khi powershell.exe bị chặn.
- Biết cách liệt kê GPO, nhóm và tài khoản đặc quyền trong AD, hiểu password spraying và đánh cắp credential, và áp dụng Microsoft security baseline để giảm thiểu.
- Phân tích được các hướng tấn công vào Azure AD/Entra ID và dùng cookbook red team, blue team cho công việc bảo mật hằng ngày.
- Nên biết trước: kiến thức cơ bản về Windows, Active Directory và các khái niệm bảo mật; đã từng viết script sẽ giúp đọc nhanh hơn.
