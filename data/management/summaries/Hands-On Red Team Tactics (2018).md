---
stem: Hands-On Red Team Tactics (2018)
by: claude
model: non-claude
date: 2026-11-14 00:27
---

# Hands-On Red Team Tactics (2018)

## Lĩnh vực
- Offensive Security/Red Teaming & Adversary Emulation/C2 & Tradecraft
- Offensive Security/Penetration Testing/Methodology & Kali Linux
- Offensive Security/Penetration Testing/Active Directory Attacks

## Cấp độ
Trung cấp

## Tag
Cobalt Strike, Metasploit, PowerShell Empire, Armitage, Koadic, Pivoting, DeathStar, Redirector

## Sách nói về
Sách thực hành về kỹ thuật và công cụ red team. Phần mở đầu so sánh pentest với red-teaming và điểm qua các phương pháp luận OWASP, OSSTMM, ISSAF, PTES. Các chương tiếp theo giới thiệu MSFvenom Payload Creator, Koadic, Metasploit cùng Armitage, team server và script Cortana, rồi hướng dẫn lập kế hoạch một bài tập red team với Cobalt Strike.

Phần sau đi vào reverse shell và pivoting qua SSH, Meterpreter, kể cả pivoting nhiều tầng. Sách dùng Empire để hậu khai thác trên Windows, Linux, macOS và chiếm Domain Controller, có tự động hoá bằng DeathStar. Tiếp đó là listener, beacon và Aggressor Script của Cobalt Strike, kênh C2 ẩn, cách che giấu hạ tầng C2 bằng redirector. Các chương cuối bàn về persistence và data exfiltration.

## Đọc xong, bạn sẽ học được
- Phân biệt red-teaming với pentest truyền thống và nắm các phương pháp luận PTES, OSSTMM, ISSAF, OWASP.
- Biết cách tạo payload bằng MSFvenom Payload Creator, Koadic và phối hợp nhóm qua team server của Metasploit/Armitage.
- Biết cách dựng và tuỳ biến team server Cobalt Strike, dùng listener, beacon và viết Aggressor Script.
- Thực hiện được pivoting qua SSH, Meterpreter port forwarding và pivoting nhiều tầng để vào sâu mạng nội bộ.
- Biết cách dùng Empire để hậu khai thác trên Windows, Linux, macOS và chiếm Domain Controller bằng DeathStar.
- Hiểu cách tổ chức hạ tầng C2, kênh C2 ẩn và che giấu máy chủ C2 bằng redirector.
- Nên biết trước: Linux, mạng TCP/IP và pentest cơ bản với Metasploit. Công cụ và phiên bản trong sách là của năm 2018. Empire bản gốc đã ngừng phát triển, nay do BC Security duy trì, nên khi thực hành cần đối chiếu với phiên bản hiện tại.
