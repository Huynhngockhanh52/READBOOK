---
stem: TCP-IP Network Administration (2002)
by: claude
model: non-claude
date: 2026-11-14 00:23
---

# TCP-IP Network Administration (2002)

## Lĩnh vực
- Computer Networking/Networking Fundamentals
- Operating Systems & Administration/Linux & Shell

## Cấp độ
Trung cấp

## Tag
TCP/IP, Unix, Routing, BIND, sendmail, Apache, NFS, DHCP

## Sách nói về
Đây là cẩm nang quản trị mạng TCP/IP trên Unix của Craig Hunt (O'Reilly, ấn bản 2002), lấy Linux và Solaris làm ví dụ. Ba chương đầu trình bày lý thuyết: kiến trúc phân lớp TCP/IP, địa chỉ IP, bảng định tuyến, ARP, port và socket, rồi đến các dịch vụ mạng như DNS, thư điện tử, máy chủ file và máy chủ cấu hình.

Phần còn lại là thực hành: lập kế hoạch mạng, cấu hình kernel và inetd/xinetd, cấu hình giao diện mạng và PPP, định tuyến tĩnh và định tuyến động bằng gated, dựng DNS với BIND, chia sẻ tài nguyên qua NFS, Samba, NIS, DHCP, rồi cấu hình sendmail và Apache. Bản đầy đủ còn có chương về bảo mật mạng, chương xử lý sự cố và các phụ lục tham khảo. Một số công cụ trong sách như gated, NIS, nslookup nay đã cũ.

## Đọc xong, bạn sẽ học được
- Hiểu cách địa chỉ IP, subnet, bảng định tuyến, ARP và port/socket phối hợp với nhau để chuyển dữ liệu qua mạng TCP/IP.
- Biết cách lập kế hoạch địa chỉ, định tuyến và dịch vụ tên trước khi đưa một mạng Unix vào hoạt động.
- Biết cách cấu hình giao diện mạng bằng ifconfig và PPP, dựng bảng định tuyến tĩnh, và chạy RIP, OSPF, BGP qua gated.
- Tự dựng được máy chủ DNS bằng BIND (cấu hình resolver, named, zone file) và kiểm tra bằng nslookup.
- Biết cách triển khai NFS, Samba, NIS, DHCP, máy chủ POP/IMAP, và viết hoặc kiểm thử cấu hình sendmail.cf, httpd.conf của Apache.
- Nên biết trước: dòng lệnh và quản trị Unix/Linux cơ bản; sách ra năm 2002 nên cần đối chiếu với công cụ hiện nay (ip, systemd, dig, Postfix).
