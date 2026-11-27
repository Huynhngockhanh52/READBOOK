---
stem: Web Application Advanced Hacking (2020)
by: claude
model: non-claude
date: 2026-11-14 00:42
---

# Web Application Advanced Hacking (2020)

## Lĩnh vực
- Offensive Security/Web Application Security/Web App Testing
- Offensive Security/Web Application Security/API Security

## Cấp độ
Chuyên sâu

## Tag
Insecure Deserialization, Type Juggling, NoSQL Injection, GraphQL, SSRF, JWT, SAML, OAuth 2.0

## Sách nói về
Đây là sách thực hành ngắn (118 trang) về các lỗ hổng web nâng cao, vượt ra ngoài nhóm lỗi cơ bản. Mỗi chương giải thích một kỹ thuật và có ví dụ khai thác. Phần đầu nói về insecure deserialization (PHP Object Injection, Python pickle) và type juggling trong PHP. Tiếp theo là NoSQL injection trên MongoDB và hai CVE của CouchDB. Sau đó sách hướng dẫn dò schema GraphQL và chèn SQL qua truy vấn GraphQL.

Phần sau nói về cloud storage cấu hình sai (S3 bucket) và SSRF ở nhiều dạng: dùng SSRFmap, SSRF trong môi trường cloud, kết hợp XXE, LFI, Gopher và URL redirect. Kế đến là các lỗi logic như host header poisoning, mass assignment và DOM clobbering. Ba chương cuối tấn công các cơ chế xác thực JWT, SAML và OAuth 2.0.

## Đọc xong, bạn sẽ học được
- Hiểu vì sao insecure deserialization dẫn tới PHP Object Injection và thực thi mã qua Python pickle, và nhận ra lỗi so sánh lỏng (type juggling) trong PHP.
- Biết cách kiểm thử NoSQL injection trên MongoDB, khai thác giao diện CouchDB qua CVE-2017-12635 và CVE-2017-12636, và dò schema GraphQL để tìm chỗ chèn SQL.
- Biết cách khai thác SSRF bằng SSRFmap, kết hợp với XXE, LFI, Gopher hoặc URL redirect, kể cả trong môi trường cloud, và tự động dò tìm S3 bucket bị cấu hình sai.
- Phân tích được lỗi logic nghiệp vụ như host header poisoning, mass assignment, replay attack, HTTP response splitting, DOM clobbering và vượt giới hạn nghiệp vụ.
- Biết cách tấn công JWT (đổi thuật toán ký, crack secret), SAML (XSW, signature stripping, XXE qua assertion) và OAuth 2.0 (redirect URI kiểm tra lỏng, CSRF, replay authorization code, lạm dụng scope).
- Nên biết trước: pentest web cơ bản (HTTP, OWASP Top 10, dùng proxy như Burp Suite) và đọc được code PHP/Python.
