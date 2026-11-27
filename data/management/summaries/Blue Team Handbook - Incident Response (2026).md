---
stem: Blue Team Handbook - Incident Response (2026)
by: claude
model: non-claude
date: 2026-11-14 00:11
---

# Blue Team Handbook - Incident Response (2026)

## Lĩnh vực
- Digital Forensics & Incident Response/Incident Response
- Digital Forensics & Incident Response/Computer Forensics/Windows Forensics

## Cấp độ
Trung cấp

## Tag
MITRE ATT&CK, NIST, PowerShell, WinRM, KAPE, DeepBlueCLI, lsof, iptables

## Sách nói về
Đây là cẩm nang thực hành về ứng phó sự cố (incident response) cho đội blue team. Phần đầu so sánh vòng đời IR của NIST và SANS, mô hình Time Based Security, và cách dùng MITRE ATT&CK để chọn dữ liệu cần thu thập trước. Sau đó sách đi qua sáu giai đoạn: chuẩn bị, nhận diện, ngăn chặn, loại bỏ, khôi phục và rút kinh nghiệm. Tiếp theo là phần kỹ năng vận hành: chọn chỉ số đo lường, vai trò incident commander, vòng OODA, mẫu biểu, liên lạc mã hoá bằng GnuPG, và cách kẻ tấn công trinh sát rồi chuẩn bị công cụ.

Nửa sau tập trung vào điều tra trên máy. Với Windows, sách xem xét tiến trình, các vị trí auto-start trong registry, scheduled task, KAPE, DeepBlueCLI và SQL Server. Với Linux, sách hướng dẫn dump bộ nhớ, dùng lsof, ngăn chặn bằng iptables, rồi kiểm tra lại bằng hping và OpenVAS. Chương cuối là bộ lệnh PowerShell để thu thập dữ liệu từ máy Windows từ xa qua WinRM.

## Đọc xong, bạn sẽ học được
- Hiểu và so sánh được vòng đời IR của NIST và SANS, biết dùng MITRE ATT&CK để quyết định nên thu thập dữ liệu nào trước.
- Biết cách xử lý một sự cố qua sáu giai đoạn: làm incident commander, dùng mẫu biểu IR và liên lạc qua email mã hoá bằng GnuPG.
- Biết cách tìm dấu hiệu xâm nhập trên Windows (tiến trình lạ, khoá registry auto-start, scheduled task) và thu thập tự động bằng KAPE, DeepBlueCLI.
- Biết cách thu thập dữ liệu volatile trên Linux (dump bộ nhớ, lsof), chặn kẻ tấn công bằng iptables và kiểm tra lại bằng hping, OpenVAS.
- Tự viết được lệnh PowerShell qua WinRM để lấy thông tin tài khoản, kết nối mạng, dịch vụ, driver, hotfix và Alternate Data Streams từ máy Windows từ xa.
- Nên biết trước: quản trị Windows và Linux cơ bản, dùng được dòng lệnh, nắm kiến thức nền về mạng TCP/IP.
