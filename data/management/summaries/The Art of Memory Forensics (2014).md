---
stem: The Art of Memory Forensics (2014)
by: claude
model: non-claude
date: 2026-11-14 00:41
---

# The Art of Memory Forensics (2014)

## Lĩnh vực
- Digital Forensics & Incident Response/Memory Forensics
- Malware & Reverse Engineering/Malware Analysis
- Operating Systems & Administration/Operating System Internals

## Cấp độ
Chuyên sâu

## Tag
Volatility, Memory acquisition, Windows internals, Linux kernel, Mac OS X, Rootkit, Pool scanning, Timeline analysis

## Sách nói về
Đây là cẩm nang chuyên sâu về memory forensics, do nhóm phát triển Volatility viết. Sách hướng dẫn thu thập và phân tích RAM trên Windows, Linux và Mac. Phần I trình bày nền tảng: kiến trúc PC, cách hệ điều hành quản lý tiến trình và bộ nhớ, các cấu trúc dữ liệu, cách dùng Volatility Framework và các công cụ thu thập bộ nhớ.

Phần II dài nhất, đi sâu vào Windows: pool allocation, tiến trình, handle, token, cách tìm malware trong bộ nhớ tiến trình, registry, event log, kết nối mạng, dịch vụ, rootkit kernel và GUI subsystem. Phần này cũng chỉ ra những dấu vết của ổ đĩa còn nằm trong RAM, rồi dùng chúng để dựng lại sự kiện và lập timeline. Phần III và IV đi theo cách tương tự cho Linux (có case study về rootkit Phalanx2) và Mac.

## Đọc xong, bạn sẽ học được
- Hiểu cách Windows, Linux và Mac tổ chức tiến trình, bộ nhớ ảo và cấu trúc kernel, từ đó biết những dấu vết nào có thể tìm thấy trong RAM.
- Biết cách thu thập ảnh bộ nhớ đúng quy trình trên cả ba hệ điều hành mà vẫn giữ được tính toàn vẹn của chứng cứ.
- Biết cách dùng Volatility để lấy ra tiến trình, handle, DLL, kết nối mạng, khóa registry và dịch vụ từ một ảnh RAM.
- Phát hiện mã độc chèn vào tiến trình (code injection) và rootkit chạy ở userland hoặc kernel, bằng pool scanning, đối chiếu các danh sách tiến trình và kiểm tra hook.
- Dựng lại chuỗi sự kiện và lập timeline của một sự cố từ dấu vết trong bộ nhớ, kết hợp với dấu vết trên ổ đĩa.
- Nên biết trước: kiến thức cơ bản về hệ điều hành, lập trình C, pháp y số và ứng cứu sự cố. Sách viết cho Volatility 2.x nên cần đối chiếu các lệnh với Volatility 3 hiện nay.
