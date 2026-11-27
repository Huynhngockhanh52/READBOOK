---
stem: Grokking Web Application Security (2024)
by: claude
model: non-claude
date: 2026-11-14 00:18
---

# Grokking Web Application Security (2024)

## Lĩnh vực
- Application & Cloud Security/Secure Coding
- Offensive Security/Web Application Security

## Cấp độ
Trung cấp

## Tag
XSS, CSRF, SQL Injection, HTTPS/TLS, Authentication, Session management, SSRF, OWASP

## Sách nói về
Đây là cẩm nang có minh hoạ theo phong cách Grokking, viết cho lập trình viên web chứ không nhắm tới chuyên gia bảo mật. Tác giả là người lập ra Hacksplaining. Phần 1 đặt nền tảng: hiểu kẻ tấn công, các cơ chế bảo vệ có sẵn của trình duyệt, mã hoá, bảo mật web server, và cách đưa bảo mật thành một phần của quy trình phát triển.

Phần 2 đi qua từng nhóm lỗ hổng: lỗi phía trình duyệt, lỗi tầng mạng, xác thực, phiên đăng nhập, phân quyền, payload độc hại, injection và rủi ro từ mã bên thứ ba. Sách cũng nói về trường hợp ứng dụng bị lợi dụng làm bàn đạp tấn công người khác. Chương cuối hướng dẫn cần làm gì khi hệ thống bị hack.

## Đọc xong, bạn sẽ học được
- Hiểu các cơ chế bảo mật của trình duyệt (same-origin policy, CSP, cookie) và cách HTTPS/TLS cùng hashing bảo vệ dữ liệu.
- Biết cách phòng chống XSS, CSRF, SQL injection và command injection ngay trong mã ứng dụng web.
- Biết cách làm xác thực, quản lý phiên và phân quyền cho an toàn: lưu mật khẩu đúng cách, dùng MFA, chống chiếm phiên đăng nhập và leo thang đặc quyền.
- Nhận diện được rủi ro từ thư viện bên thứ ba, từ payload độc hại (deserialization, XXE, upload file) và từ SSRF hay open redirect.
- Biết cách đưa bảo mật vào quy trình phát triển (code review, kiểm thử tự động, logging) và xử lý sự cố khi ứng dụng bị xâm nhập.
- Nên biết trước: cách một ứng dụng web hoạt động (HTTP, HTML/JavaScript, cơ sở dữ liệu) và kinh nghiệm lập trình backend cơ bản.
