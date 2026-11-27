---
stem: Practical Memory Forensics (2022)
by: claude
model: non-claude
date: 2026-11-14 00:40
---

# Practical Memory Forensics (2022)

## Lĩnh vực
- Digital Forensics & Incident Response/Memory Forensics
- Malware & Reverse Engineering/Malware Analysis
- Digital Forensics & Incident Response/Incident Response

## Cấp độ
Trung cấp

## Tag
Volatility, FTK Imager, WinPmem, LiME, AVML, osxpmem, Fileless malware, Process injection

## Sách nói về
Đây là sách thực hành của Packt về điều tra bộ nhớ khả biến (memory forensics). Sách dùng memory image lấy từ các sự cố thật và chỉ dùng công cụ miễn phí. Phần mở đầu nói về lợi ích, mục tiêu, phương pháp và thách thức của việc phân tích bộ nhớ. Tiếp theo là các khái niệm quản lý bộ nhớ, live analysis và sự khác nhau giữa thu thập bộ nhớ một phần và toàn bộ.

Ba phần sau lần lượt đi qua Windows, Linux và macOS. Mỗi phần hướng dẫn thu thập bộ nhớ, rồi tạo Volatility profile cho Linux và macOS. Sau đó sách tái dựng hoạt động người dùng và phát hiện mã độc qua tiến trình, kết nối mạng, injection, persistence và kernel object. Phần Windows có thêm hibernation file, pagefile và crash dump.

## Đọc xong, bạn sẽ học được
- Biết cách thu thập memory dump trên Windows, Linux và macOS bằng FTK Imager, WinPmem, LiME, AVML, osxpmem, và tự tạo Volatility profile cho Linux và macOS.
- Biết cách tái dựng hoạt động người dùng từ bộ nhớ: chương trình đã chạy, tài liệu đã mở, lịch sử trình duyệt, Bash history, ứng dụng nhắn tin, mật khẩu, crypto container và Windows Registry.
- Phát hiện dấu vết mã độc, kể cả fileless malware, qua tiến trình đáng ngờ, tham số dòng lệnh, kết nối mạng, code injection và cơ chế persistence, rồi dựng timeline để tái hiện hành động của kẻ tấn công.
- Phân tích hoạt động độc hại trên Linux và macOS qua kernel object, kết nối mạng và filesystem khôi phục từ bộ nhớ.
- Biết cách khai thác các nguồn bộ nhớ thay thế như hibernation file, pagefile, swapfile và crash dump.
- Nên biết trước: cách malware hoạt động ở mức cơ bản; biết về cấu trúc bên trong hệ điều hành sẽ giúp ích nhưng không bắt buộc.
