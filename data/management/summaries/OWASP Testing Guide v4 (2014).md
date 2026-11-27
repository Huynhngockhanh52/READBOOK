---
stem: OWASP Testing Guide v4 (2014)
by: claude
model: non-claude
date: 2026-11-14 00:34
---

# OWASP Testing Guide v4 (2014)

## Lĩnh vực
- Offensive Security/Web Application Security/Web App Testing

## Cấp độ
Trung cấp

## Tag
OWASP, SQL injection, XSS, Authentication, Session management, SSL/TLS, Business logic, Clickjacking

## Sách nói về
OWASP Testing Guide v4 (2014) là cẩm nang phương pháp kiểm thử bảo mật ứng dụng web của OWASP, phát hành miễn phí theo giấy phép Creative Commons. Phần đầu trình bày nguyên tắc kiểm thử và các kỹ thuật chính như rà soát thủ công, threat modeling, code review và penetration testing. Sách cũng đưa ra một khung kiểm thử gắn với từng giai đoạn của SDLC.

Phần lớn sách là bộ test case, mỗi test case có mã OTG riêng. Các test case chia theo nhóm: thu thập thông tin, cấu hình và triển khai, quản lý danh tính, xác thực, phân quyền, quản lý phiên, kiểm tra đầu vào, xử lý lỗi, mật mã, business logic và phía client. Mỗi test case nêu mục tiêu, cách kiểm thử và công cụ gợi ý. Phần cuối hướng dẫn viết báo cáo. Tóm tắt dựa trên thông tin chung về sách.

## Đọc xong, bạn sẽ học được
- Hiểu quy trình kiểm thử bảo mật web theo OWASP và biết nên kiểm thử gì ở từng giai đoạn của SDLC.
- Biết cách thu thập thông tin về ứng dụng: fingerprint web server và framework, liệt kê entry point, kiểm tra cấu hình sai và file sót lại.
- Biết cách kiểm thử xác thực, phân quyền và quản lý phiên, gồm bypass đăng nhập, leo thang đặc quyền, IDOR, session fixation và CSRF.
- Biết cách phát hiện và xác minh các lỗi injection như SQL injection, XSS (reflected, stored, DOM), command injection, LDAP/XML injection.
- Đánh giá được cấu hình SSL/TLS, cách ứng dụng xử lý lỗi, lỗi logic nghiệp vụ và lỗi phía client như clickjacking, CORS.
- Nên biết trước: giao thức HTTP, HTML/JavaScript và cách một ứng dụng web hoạt động. Sách ra năm 2014 nên một số công cụ đã cũ; OWASP hiện đã có bản kế nhiệm là Web Security Testing Guide (WSTG).
