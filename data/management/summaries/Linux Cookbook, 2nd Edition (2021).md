---
stem: Linux Cookbook, 2nd Edition (2021)
by: claude
model: non-claude
date: 2026-11-20 10:41
---

# Linux Cookbook, 2nd Edition (2021)

## Lĩnh vực
- Operating Systems & Administration/Linux & Shell

## Cấp độ
Trung cấp

## Tag
GRUB, systemd, UEFI, sudo, chmod, cron, Wake-on-LAN, Ubuntu

## Sách nói về
Đây là cẩm nang dạng công thức (cookbook) về quản trị Linux. Bản thứ hai được viết lại sau 17 năm cho các phân hệ hiện đại, và mỗi công thức giải một việc cụ thể bằng lệnh kèm giải thích. Sách mở đầu với cài đặt (tạo USB cài đặt, phân vùng, dual-boot với Windows). Sau đó là cấu hình và cứu hộ GRUB, tắt máy, chế độ ngủ và bật máy từ xa bằng Wake-on-LAN.

Tiếp theo, sách hướng dẫn quản lý dịch vụ với systemd, quản lý người dùng, nhóm và sudo, rồi đến tệp, thư mục và phân quyền chmod. Theo thông tin chung về sách, các chương sau bàn về sao lưu, phân vùng và filesystem, OpenSSH, firewall, cài đặt phần mềm và khắc phục sự cố.

## Đọc xong, bạn sẽ học được
- Biết cách tạo USB/DVD cài đặt bằng `dd` hoặc UNetbootin, tự chia phân vùng, cài multiboot và dual-boot với Windows.
- Biết cách viết lại, tùy biến và cứu hộ GRUB từ dấu nhắc `grub>` và `grub rescue>` khi máy không khởi động được.
- Biết dùng `systemctl` để chạy, dừng, bật và tắt dịch vụ, quản lý runlevel và tìm nguyên nhân khởi động chậm.
- Biết hẹn giờ tắt máy bằng cron, hẹn giờ bật máy bằng UEFI/RTC wake-up và bật máy từ xa qua Wake-on-LAN hoặc WoWLAN.
- Biết tạo, khóa và xóa người dùng và nhóm, cấp quyền root có giới hạn qua sudoers, đặt quyền tệp và thư mục bằng `chmod` dạng số bát phân.
- Nên biết trước: dùng terminal và các lệnh Linux cơ bản.
