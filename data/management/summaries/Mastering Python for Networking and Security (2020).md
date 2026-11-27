---
stem: Mastering Python for Networking and Security (2020)
by: claude
model: non-claude
date: 2026-11-14 00:08
---

# Mastering Python for Networking and Security (2020)

## Lĩnh vực
- Offensive Security/Penetration Testing/Offensive Scripting
- Offensive Security/Penetration Testing/Reconnaissance & Attack Surface
- Software Engineering/Programming Languages/Python
- Cybercrime, Intelligence & Privacy/Privacy & Anonymity/Anonymity & Tor

## Cấp độ
Trung cấp

## Tag
Socket, Requests, httpx, Shodan, DNSPython, Paramiko, Nmap, Reverse shell

## Sách nói về
Đây là sách thực hành của Packt (ấn bản thứ hai), dạy dùng Python 3 để viết công cụ mạng và bảo mật. Phần đầu ôn nhanh Python: cấu trúc dữ liệu, hàm, lớp, ngoại lệ, module, virtualenv và IDE. Sau đó sách chuyển sang các module hệ thống, thao tác filesystem, đa luồng và concurrency.

Phần mạng đi qua socket (client/server TCP và UDP, quét cổng, reverse shell), HTTP client với urllib, requests và httpx, rồi kết nối Tor để tìm hidden service. Phần máy chủ thu thập thông tin bằng Shodan, BinaryEdge, DNSPython và fuzzing, làm việc với FTP/SSH qua paramiko và asyncSSH, rồi tự động hoá Nmap. Mục lục được cung cấp chỉ đến chương 8. Theo thông tin chung về sách, các chương sau bàn về máy quét lỗ hổng, lỗ hổng web, metadata và mật mã.

## Đọc xong, bạn sẽ học được
- Biết cách viết client/server TCP và UDP, công cụ quét cổng và reverse shell bằng module `socket`.
- Biết cách gửi request, đọc header và xử lý xác thực HTTP với `requests`, `httpx`, `urllib`, và kết nối tới hidden service trên Tor bằng Python.
- Biết cách thu thập thông tin máy chủ qua Shodan, BinaryEdge, truy vấn DNS bằng DNSPython và tìm đường dẫn có lỗ hổng bằng fuzzing.
- Tự viết được script quét FTP anonymous, kết nối SSH/SFTP bằng paramiko, pysftp, asyncSSH và kiểm tra cấu hình SSH bằng ssh-audit.
- Biết cách điều khiển Nmap từ Python (python-nmap, subprocess) và dùng script NSE để phát hiện dịch vụ và lỗ hổng.
- Nên biết trước: Python cơ bản, kiến thức nền về TCP/IP và HTTP; cần một môi trường lab được phép quét.
