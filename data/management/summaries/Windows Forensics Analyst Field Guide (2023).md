---
stem: Windows Forensics Analyst Field Guide (2023)
by: claude
model: non-claude
date: 2026-11-14 00:41
---

# Windows Forensics Analyst Field Guide (2023)

## Lĩnh vực
- Digital Forensics & Incident Response/Computer Forensics/Windows Forensics
- Digital Forensics & Incident Response/Memory Forensics

## Cấp độ
Trung cấp

## Tag
Windows Registry, Volatility, Prefetch, Amcache, $MFT, Event Log, USB artifacts, Browser artifacts

## Sách nói về
Đây là cẩm nang thực hành về điều tra số trên Windows. Sách chia làm hai phần và chương nào cũng có bài tập lab. Phần 1 giới thiệu các phiên bản Windows, hệ thống tập tin, các thuật ngữ cơ bản của điều tra số, Volume Shadow Copy (VSS) và cách dựng môi trường lab. Tiếp theo là thu thập chứng cứ theo thứ tự biến động (dữ liệu dễ mất thu trước), phân tích bộ nhớ bằng Volatility, cấu trúc Windows Registry và cách dùng Registry để lập hồ sơ về hệ thống và người dùng.

Phần 2 xem xét các artifact khác: dấu vết chạy ứng dụng (NTUSER.DAT, Amcache, Prefetch), thiết bị USB, trình duyệt (IE, Edge, Chrome, Firefox), email, event log và $MFT. Sách kết thúc bằng một tình huống phân tích máy bị nhiễm malware.

## Đọc xong, bạn sẽ học được
- Biết cách thu thập chứng cứ trên máy Windows theo thứ tự biến động, chuẩn bị bộ đồ nghề cho người ứng cứu đầu tiên (jump bag) và dựng lab để thực hành.
- Phân tích được memory dump của Windows bằng Volatility và các plugin của nó.
- Biết cách lấy ra các hive Registry rồi dùng chúng để dựng lại thông tin hệ thống và hoạt động của người dùng.
- Tìm ra được chương trình nào đã chạy, thiết bị USB nào đã cắm và lịch sử duyệt web qua Prefetch, Amcache, NTUSER.DAT và dữ liệu trình duyệt.
- Biết kết hợp event log, $MFT và email để truy vết một vụ nhiễm malware.
- Nên biết trước: dùng và quản trị Windows ở mức cơ bản, hiểu sơ về hệ thống tập tin; không cần kinh nghiệm điều tra số vì chương 1 dẫn dắt từ thuật ngữ cơ bản.
