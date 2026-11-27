---
stem: The Hacker Playbook 3 (2018)
by: claude
model: non-claude
date: 2026-11-14 00:41
---

# The Hacker Playbook 3 (2018)

## Lĩnh vực
- Offensive Security/Red Teaming & Adversary Emulation/C2 & Tradecraft
- Offensive Security/Penetration Testing/Active Directory Attacks
- Offensive Security/Web Application Security/Web App Testing
- Malware & Reverse Engineering/Malware Development & Evasion

## Cấp độ
Trung cấp

## Tag
Cobalt Strike, PowerShell Empire, BloodHound, CrackMapExec, Kerberoasting, Hashcat, Bash Bunny, Lateral movement

## Sách nói về
Đây là cuốn thứ ba trong loạt The Hacker Playbook. Sách thực hành về red team, chia chương theo các pha trong trận bóng bầu dục. Sách mở đầu bằng việc phân biệt pentest với red team và dựng hạ tầng cho chiến dịch (VPS, C2). Tiếp theo là trinh sát, giám sát mục tiêu, rồi khai thác lỗ hổng web trên lab giả lập Cyber Space Kittens.

Phần dài nhất nói về xâm nhập mạng nội bộ: tìm credential, liệt kê người dùng, leo thang đặc quyền, "living off the land" trong Windows domain, dump hash domain controller và pivot trên Linux. Các chương sau đi qua social engineering, tấn công vật lý, né AV, crack mật khẩu, một bài tập tổng hợp và cách viết báo cáo.

## Đọc xong, bạn sẽ học được
- Phân biệt được pentest với red team và biết cách dựng hạ tầng chiến dịch gồm VPS và C2 (Metasploit, Cobalt Strike, PowerShell Empire).
- Biết cách khai thác các lỗ hổng web như XSS, NoSQL injection, deserialization, template injection, SSRF, XXE trên một ứng dụng Node.js mẫu.
- Biết cách tấn công Active Directory: liệt kê người dùng khi chưa có credential, Kerberoasting, dùng BloodHound tìm đường leo thang, dump hash domain controller và lateral movement.
- Tự viết được keylogger và dropper đơn giản, biết cách biên dịch lại Meterpreter và làm rối mã PowerShell để né AV và giám sát mạng.
- Biết cách crack nhanh nhiều mật khẩu bằng Hashcat, lên chiến dịch phishing và dùng thiết bị như máy clone thẻ, Bash Bunny, Packet Squirrel.
- Nên biết trước: pentest cơ bản, Kali Linux, Windows/Active Directory, PowerShell và một ít lập trình; đã đọc THP2 hoặc sách tương đương thì đọc sẽ dễ hơn.
