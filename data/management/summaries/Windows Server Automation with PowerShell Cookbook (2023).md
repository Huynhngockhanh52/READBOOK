---
stem: Windows Server Automation with PowerShell Cookbook (2023)
by: claude
model: non-claude
date: 2026-11-20 10:49
---

# Windows Server Automation with PowerShell Cookbook (2023)

## Lĩnh vực
- Operating Systems & Administration/Windows Server & PowerShell
- Defensive Security/Security Operations/Endpoint Security

## Cấp độ
Trung cấp

## Tag
PowerShell 7, Active Directory, Group Policy, DHCP, DNS, JEA, SMB, Storage Spaces

## Sách nói về
Sách thực hành dạng cookbook về tự động hoá quản trị Windows Server bằng PowerShell 7. Mỗi recipe đi theo cùng một khuôn: chuẩn bị, các bước làm, giải thích và phần mở rộng. Ba chương đầu dựng môi trường làm việc: cài PowerShell 7 (có cách cài qua Chocolatey), profile, VS Code, PSReadLine, lớp tương thích Windows PowerShell, RSAT, PowerShellGet, kho package nội bộ và ký script. Sau đó sách đi vào .NET, đến mức tự viết extension C# và cmdlet.

Các chương sau tự động hoá hạ tầng: dựng forest, domain controller và child domain, quản lý user, group, GPO và replication trong Active Directory; cấu hình IP, DHCP (có failover) và DNS. Tiếp theo là bảo mật với JEA, event log, script block logging, chính sách mật khẩu và Defender. Phần cuối nói về đĩa, Storage Replica, Storage Spaces, chia sẻ dữ liệu qua NTFS, SMB, iSCSI, FSRM, và quản lý máy in.

## Đọc xong, bạn sẽ học được
- Biết cách cài và cấu hình PowerShell 7 cho doanh nghiệp: dựng kho package nội bộ, ký script, chạy module cũ qua lớp tương thích, gọi .NET trực tiếp và tự viết cmdlet bằng C#.
- Tự viết được script dựng forest và domain controller, tạo user và group hàng loạt từ file CSV, tạo GPO và xuất báo cáo về user và máy tính trong AD.
- Biết cách tự động cấu hình DHCP (scope, reservation, failover hoặc load balancing) và DNS (zone, resource record, forwarding).
- Biết cách siết bảo mật máy chủ bằng JEA, script block logging, tra sự kiện đăng nhập trong event log, đặt chính sách mật khẩu AD và quản lý Windows Defender.
- Biết cách quản lý đĩa, Storage Spaces, SMB share, iSCSI target, quota và lọc file bằng FSRM, cùng máy in và printer pool bằng PowerShell.
- Nên biết trước: kiến thức quản trị Windows Server cơ bản (AD, DNS, DHCP), cú pháp PowerShell căn bản, và một lab máy ảo để chạy các recipe.
