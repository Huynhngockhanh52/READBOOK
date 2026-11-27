---
stem: iOS Forensics for Investigators (2022)
by: claude
model: non-claude
date: 2026-11-14 00:42
---

# iOS Forensics for Investigators (2022)

## Lĩnh vực
- Digital Forensics & Incident Response/Mobile Forensics/iOS Forensics

## Cấp độ
Trung cấp

## Tag
Cellebrite Physical Analyzer, Cellebrite UFED, Magnet AXIOM, Elcomsoft iOS Forensic Toolkit, checkra1n, APOLLO, iTunes backup, iCloud

## Sách nói về
Đây là sách thực hành về điều tra số trên thiết bị iOS. Sách chia làm ba phần theo quy trình thu thập, phân tích và báo cáo. Phần đầu giải thích filesystem của iOS, cách xác thực người dùng và cơ chế Data Protection, cùng quy trình điều tra từ khâu thu giữ đến khâu báo cáo. Sau đó sách so sánh ba cách thu thập logical, filesystem và physical, có hướng dẫn jailbreak bằng checkra1n và triage thiết bị.

Phần phân tích chiếm nhiều trang nhất. Sách dùng Cellebrite Physical Analyzer, Magnet AXIOM và công cụ mã nguồn mở để khai thác artifact về pattern-of-life, vị trí, kết nối mạng, Bluetooth, Safari, email, tin nhắn (kể cả tin đã xoá), ảnh, video và ứng dụng bên thứ ba. Sách cũng đề cập thiết bị bị khoá, iTunes backup và iCloud. Chương cuối hướng dẫn viết báo cáo và dựng timeline.

## Đọc xong, bạn sẽ học được
- Hiểu filesystem, cơ chế xác thực và Data Protection của iOS, và chúng ảnh hưởng thế nào đến việc thu thập chứng cứ.
- Biết cách chọn và thực hiện logical hoặc filesystem acquisition bằng Cellebrite UFED, Elcomsoft hoặc jailbreak checkra1n, kể cả thu thập BFU trên máy bị khoá và lấy dữ liệu từ iTunes backup, iCloud.
- Biết cách tìm và kiểm chứng các artifact phổ biến như dữ liệu vị trí (GPS, trạm phát sóng, Wi-Fi), tin nhắn, email, metadata EXIF, lịch sử Safari và dữ liệu ứng dụng bên thứ ba.
- Phân tích được pattern-of-life từ timestamp, log và sự kiện hệ thống bằng APOLLO để dựng lại hoạt động của người dùng.
- Biết cách viết báo cáo pháp y và dựng timeline bằng Cellebrite Physical Analyzer và Magnet AXIOM.
- Nên biết trước: nguyên tắc cơ bản của pháp y số và cách bảo toàn chứng cứ. Biết đọc SQLite và plist sẽ có lợi. Các công cụ thương mại (Cellebrite, AXIOM, Elcomsoft) cần mua giấy phép mới thực hành được.
