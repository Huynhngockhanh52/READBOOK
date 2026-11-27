---
stem: Python for Security and Networking (2023)
by: claude
model: non-claude
date: 2026-11-14 00:21
---

# Python for Security and Networking (2023)

## Lĩnh vực
- Offensive Security/Penetration Testing/Offensive Scripting
- Offensive Security/Penetration Testing/Reconnaissance & Attack Surface
- Software Engineering/Programming Languages/Python

## Cấp độ
Trung cấp

## Tag
Scapy, Socket, Nmap, Paramiko, Requests, JWT, Packet sniffing, OSINT

## Sách nói về
Đây là sách thực hành dạy viết script Python cho các việc trong an ninh mạng và quản trị mạng. Phần đầu ôn lại Python: cấu trúc dữ liệu, lớp, module và virtual environment. Sau đó sách giới thiệu các gói lập trình hệ thống như subprocess, threading và cách chạy đồng thời.

Phần mạng bắt đầu với socket: quét cổng, reverse shell, client/server TCP và UDP, kết nối TLS. Tiếp theo là lập trình HTTP và xác thực bằng requests, OAuth, JWT, rồi bắt và phân tích gói tin bằng scapy. Các chương sau bàn về OSINT (Google Dorks, SpiderFoot, DNSRecon), làm việc với FTP/SSH qua paramiko và tự động hoá Nmap. Mục lục được cung cấp dừng ở chương 9 (máy quét lỗ hổng). Bản đầy đủ còn có các chương về lỗ hổng web, CVE, metadata, brute-force và mật mã.

## Đọc xong, bạn sẽ học được
- Biết cách viết công cụ mạng bằng socket: quét cổng, client/server TCP và UDP, reverse shell, kết nối bảo mật bằng TLS.
- Biết cách bắt, chèn và đọc gói tin từ file pcap bằng scapy, chạy traceroute và phát hiện tấn công ARP spoofing.
- Biết cách viết HTTP client bằng requests và xử lý các cơ chế xác thực, OAuth và JWT.
- Biết cách thu thập thông tin về máy chủ bằng Google Dorks, SpiderFoot, DNSPython/DNSRecon và fuzzing.
- Tự động hoá việc quét cổng và tìm dịch vụ bằng python-nmap và script NSE; kiểm tra FTP ẩn danh và độ an toàn của máy chủ SSH bằng paramiko.
- Nên biết trước: Python cơ bản và kiến thức nền về mạng TCP/IP.
