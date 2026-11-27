---
stem: Android Forensics (2011)
by: claude
model: non-claude
date: 2026-11-13 20:45
---

# Android Forensics (2011)

## Lĩnh vực
- Digital Forensics & Incident Response/Mobile Forensics/Android Forensics

## Cấp độ
Trung cấp

## Tag
Android, ADB, Android SDK, YAFFS2, SQLite, AFLogical, Rooting, Physical acquisition

## Sách nói về
Sách chuyên khảo về pháp y thiết bị Android, xuất bản năm 2011, nên nội dung gắn với thời Android 2.x. Phần đầu kể lịch sử nền tảng, giới thiệu AOSP, Android Market và hướng dẫn nhanh về Linux. Tiếp theo, sách trình bày phần cứng thiết bị, Android SDK, emulator và ADB, rồi các hệ thống tệp (YAFFS2, ext, FAT) và những cách ứng dụng lưu dữ liệu.

Nửa sau bàn về bảo mật thiết bị, dữ liệu và ứng dụng. Sách hướng dẫn thu thập dữ liệu ở mức logic và vật lý, kể cả trường hợp thiết bị có mã khoá. Chương cuối phân tích dữ liệu của các ứng dụng phổ biến. Các ví dụ làm từng bước bằng công cụ miễn phí, mã nguồn mở và chạy được trên emulator, nên không cần có máy thật.

## Đọc xong, bạn sẽ học được
- Hiểu kiến trúc phần cứng và phần mềm của Android, gồm bộ nhớ NAND flash, phân vùng và cách ứng dụng lưu dữ liệu (SQLite, shared preferences, tệp).
- Biết cách dựng môi trường điều tra bằng Android SDK và emulator, rồi dùng ADB để truy cập và trích xuất dữ liệu từ thiết bị.
- Phân tích được các hệ thống tệp YAFFS2, ext, FAT và cơ sở dữ liệu SQLite để khôi phục bằng chứng.
- Biết cách thu thập dữ liệu ở mức logic (ví dụ AFLogical) và mức vật lý (tạo image phân vùng trên máy đã root), cũng như cách xử lý khi gặp mã khoá màn hình.
- Tìm và diễn giải được dữ liệu của các ứng dụng như tin nhắn, danh bạ, trình duyệt, email và bản đồ.
- Nên biết trước: dòng lệnh Linux cơ bản. Sách viết cho Android 2.x nên nhiều kỹ thuật không còn dùng được nguyên vẹn trên Android hiện đại, vốn mặc định mã hoá và dùng ext4/F2FS.
