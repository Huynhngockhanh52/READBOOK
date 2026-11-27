---
stem: Web Hacking Arsenal (2024)
by: claude
model: non-claude
date: 2026-11-14 00:42
---

# Web Hacking Arsenal (2024)

## Lĩnh vực
- Offensive Security/Web Application Security/Web App Testing
- Offensive Security/Penetration Testing/Reconnaissance & Attack Surface

## Cấp độ
Trung cấp

## Tag
XSS, SQLMap, SSTI, CSP Bypass, DOM Clobbering, CSRF, Nuclei, Subdomain Takeover

## Sách nói về
Sách thực hành về kiểm thử xâm nhập ứng dụng web hiện đại. Chương đầu giải thích HTTP, HTTP/2, cách mã hoá dữ liệu, kiến trúc trình duyệt và các cơ chế bảo mật như SOP, CSP, cookie, iframe sandbox, HSTS. Chương này có ví dụ bypass SOP qua CVE và lỗi giả mạo thanh địa chỉ. Chương 2 dựng quy trình trinh sát: dò ASN, quét cổng bằng Masscan, liệt kê subdomain, chiếm subdomain, crawl, fingerprint và quét lỗ hổng bằng Nuclei.

Phần khai thác gồm các lỗi injection phía server (SQLi với SQLMap, RCE, SSTI, NoSQL). Tiếp theo là một chương dài về XSS: payload theo ngữ cảnh, DOM XSS trong jQuery, AngularJS và React, cách vượt CSP, DOM clobbering và mXSS. Sau đó đến CSRF, kể cả CSRF với JSON. Mục lục được cung cấp dừng ở chương 5, nên phần tóm tắt chỉ bao quát đến đó.

## Đọc xong, bạn sẽ học được
- Hiểu cách HTTP và trình duyệt vận hành cùng các chính sách SOP, CSP, cookie, HSTS, và phân biệt được ngoại lệ chính sách với bypass thật sự.
- Biết cách dựng chuỗi trinh sát bằng Masscan, httpx, ShuffleDNS, Gobuster và Nuclei để vẽ bề mặt tấn công và phát hiện subdomain takeover.
- Khai thác SQL injection bằng SQLMap đến mức thực thi lệnh từ xa, đồng thời nhận diện và khai thác SSTI và NoSQL injection.
- Phân tích source/sink để tìm DOM XSS, viết payload theo ngữ cảnh và vượt qua htmlspecialchars, CSP, bộ lọc HTML bằng DOM clobbering và mXSS.
- Biết cách leo thang XSS thành chiếm tài khoản, keylogging hoặc phishing, và khai thác CSRF kể cả với request dạng JSON.
- Nên biết trước: HTTP, HTML/JavaScript, dòng lệnh Linux và các khái niệm pentest cơ bản.
