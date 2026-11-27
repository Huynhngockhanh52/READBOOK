---
stem: Network protocols for security professionals (2022)
by: claude
model: non-claude
date: 2026-11-20 10:43
---

# Network protocols for security professionals (2022)

## Lĩnh vực
- Defensive Security/Network Security
- Offensive Security/Penetration Testing
- Digital Forensics & Incident Response/Network Forensics
- Computer Networking/Networking Fundamentals

## Cấp độ
Trung cấp

## Tag
TCP/IP, Wireshark, Pyshark, ARP spoofing, Fuzzing, IPSec, SSL/TLS, DDoS

## Sách nói về
Cẩm nang thực hành về bảo mật mạng xét từ góc độ giao thức. Sách trình bày cả cách tấn công lẫn cách phòng thủ. Phần 1 dựng nền tảng: kiến trúc mạng doanh nghiệp và trung tâm dữ liệu (topology L2/L3, vành đai mạng, data/control/management plane, SDN/NFV, cloud). Tiếp theo là cấu trúc các giao thức STP, VLAN, ARP, IP, TCP, UDP, QUIC và các giao thức bảo mật như PKI, IPSec, SSL/TLS, RADIUS/TACACS+. Phần này khép lại bằng công cụ bảo mật và kỹ thuật fuzzing để tìm lỗ hổng giao thức.

Phần 2 phân tích các tấn công nhắm vào mạng và vào từng plane của thiết bị mạng. Phần này cũng dạy nghe lén và mổ xẻ lưu lượng bằng Wireshark, TCPdump, Pyshark, LUA, rồi phát hiện bất thường dựa trên baseline. Phần 3 đi qua từng giao thức, bắt đầu bằng cách tạo và chặn tấn công L2, ICMP và TCP/UDP. Mục lục được cung cấp dừng ở chương 10. Theo thông tin chung về sách, các chương sau còn nói về Wi-Fi, định tuyến, DNS và dịch vụ ứng dụng.

## Đọc xong, bạn sẽ học được
- Hiểu cách các giao thức L2–L4 (STP, VLAN, ARP, IP, TCP, UDP, QUIC) hoạt động và điểm yếu của chúng trong mạng doanh nghiệp.
- Phân biệt được tấn công vào data, control và management plane của thiết bị mạng, và biết cách phòng chống từng loại.
- Biết cách bắt và mổ xẻ gói tin bằng Wireshark, TCPdump, script Pyshark và dissector LUA, rồi dựng baseline để nhận ra lưu lượng bất thường.
- Tái hiện và phòng chống được các tấn công ARP spoofing, session hijacking, flooding/DDoS, cùng các tấn công L2, ICMP và TCP/UDP.
- Biết cách tìm lỗ hổng giao thức bằng fuzzing black box và xử lý khi gây ra crash.
- Nên biết trước: kiến thức mạng TCP/IP cơ bản và dòng lệnh Linux; biết Python sẽ giúp theo phần Pyshark và script.
