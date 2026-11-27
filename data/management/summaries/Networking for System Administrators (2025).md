---
stem: Networking for System Administrators (2025)
by: claude
model: non-claude
date: 2026-11-14 00:19
---

# Networking for System Administrators (2025)

## Lĩnh vực
- Computer Networking/Networking Fundamentals
- Operating Systems & Administration
- Cryptography/Cryptographic Protocols & PKI

## Cấp độ
Trung cấp

## Tag
TCP/IP, IPv6, DNS, TLS, tcpdump, traceroute, netstat, ss

## Sách nói về
Cẩm nang thực hành của Michael W. Lucas dành cho quản trị viên hệ thống (sysadmin). Mục tiêu là giúp họ hiểu mạng đủ sâu để tự tìm ra nguyên nhân sự cố và trao đổi có bằng chứng với đội mạng, thay vì cứ "đổ lỗi cho firewall". Sách mở đầu bằng mô hình phân tầng, rồi lần lượt đi qua Ethernet (MTU, ARP, VLAN), IPv4 với subnet và NAT, IPv6, cuối cùng là ICMP, UDP, TCP, cổng logic, trạng thái kết nối và packet filter.

Nửa sau của sách tập trung vào công cụ và cách xử lý sự cố. Các phần gồm: xem kết nối bằng netstat và ss trên Windows, Linux, FreeBSD; chứng chỉ, chuỗi tin cậy, TLS và QUIC; DNS; quy tắc khi kiểm thử mạng; dò đường bằng traceroute, MTR; và bắt gói tin bằng tcpdump.

## Đọc xong, bạn sẽ học được
- Hiểu mô hình phân tầng mạng và dùng nó để xác định sự cố nằm ở tầng nào: physical, datalink, network hay transport.
- Biết cách xem cấu hình interface, tính subnet và netmask, phát hiện lỗi MTU, ARP và Neighbor Discovery trên cả IPv4 lẫn IPv6.
- Phân tích được kết nối TCP/UDP, cổng đang lắng nghe và trạng thái kết nối bằng netstat, ss, lsof trên Windows, Linux và FreeBSD.
- Biết cách kiểm tra chứng chỉ, chuỗi tin cậy và phiên bản TLS, đồng thời tránh các lỗi thường gặp khi quản lý và tự động gia hạn chứng chỉ.
- Biết cách chẩn đoán lỗi DNS, dò đường bằng traceroute và MTR, bắt gói tin bằng tcpdump để có bằng chứng khi báo lỗi.
- Nên biết trước: quản trị server cơ bản và dùng dòng lệnh trên Linux/Unix hoặc Windows.
