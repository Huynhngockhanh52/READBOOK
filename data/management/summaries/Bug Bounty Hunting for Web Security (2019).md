---
stem: Bug Bounty Hunting for Web Security (2019)
by: claude
model: non-claude
date: 2026-11-14 00:09
---

# Bug Bounty Hunting for Web Security (2019)

## Lĩnh vực
- Offensive Security/Web Application Security/Bug Bounty
- Offensive Security/Web Application Security/Web App Testing

## Cấp độ
Cơ bản

## Tag
Burp Suite, OWASP ZAP, Kali Linux, XSS, CSRF, XXE, SQL Injection, Command Injection

## Sách nói về
Đây là sách nhập môn thực hành về săn lỗi bug bounty trên ứng dụng web. Phần đầu giới thiệu các nền tảng bug bounty và ba công cụ Burp Suite, OWASP ZAP, WebGoat. Sau đó sách hướng dẫn dựng môi trường ảo với Kali Linux và cài proxy cho trình duyệt.

Phần chính đi qua từng nhóm lỗ hổng: CSRF, XSS, header injection và URL redirection, upload file độc hại để chiếm và deface website, điểm yếu của bản ghi SPF, XXE, OS command injection dùng Burp Intruder, rồi HTML injection và SQL injection. Mỗi chương giải thích lỗ hổng, cách phát hiện và cách khai thác trong lab. Phụ lục giới thiệu công cụ dùng kèm Burp Suite và cho thấy mã nguồn bị lộ giúp ích thế nào khi thu thập thông tin.

## Đọc xong, bạn sẽ học được
- Hiểu cách các nền tảng bug bounty vận hành và quy trình tìm lỗi trên một ứng dụng web.
- Biết cách dựng lab ảo với Kali Linux và WebGoat, rồi chặn và sửa request qua proxy Burp Suite hoặc OWASP ZAP.
- Biết cách phát hiện và khai thác CSRF, XSS, header injection và URL redirection.
- Biết cách dùng XXE để đọc file cấu hình hệ thống và dùng Burp Intruder để chèn lệnh hệ điều hành.
- Nhận ra lỗi upload file độc hại, HTML injection, SQL injection và cấu hình SPF yếu cho phép giả mạo email.
- Nên biết trước: biết sơ về HTTP, HTML/JavaScript và thao tác Linux cơ bản thì sẽ theo kịp các bài lab dễ hơn.
