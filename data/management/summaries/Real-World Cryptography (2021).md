---
stem: Real-World Cryptography (2021)
by: claude
model: non-claude
date: 2026-11-14 00:15
---

# Real-World Cryptography (2021)

## Lĩnh vực
- Cryptography/Applied Cryptography
- Cryptography/Cryptographic Protocols & PKI

## Cấp độ
Trung cấp

## Tag
AES-GCM, ChaCha20-Poly1305, HMAC, ECDH, TLS 1.3, Signal, Zero-knowledge proof, Post-quantum

## Sách nói về
Đây là sách mật mã ứng dụng dành cho kỹ sư phần mềm và người làm bảo mật. Sách tập trung vào cách các thuật toán được dùng trong hệ thống thật và dùng ít chứng minh toán học. Phần 1 trình bày các primitive: hàm băm, MAC, mã hoá xác thực, trao đổi khoá, mã hoá bất đối xứng và mã hoá lai, chữ ký số và zero-knowledge proof, sinh số ngẫu nhiên và quản lý bí mật.

Phần 2 cho thấy các primitive được ghép thành giao thức: TLS và Noise để bảo vệ kênh truyền, mã hoá đầu-cuối (PGP, Signal), xác thực người dùng và đồng thuận BFT trong tiền mã hoá. Phần này cũng nói về mật mã phần cứng, mật mã hậu lượng tử và các hướng mới như MPC, FHE. Chương cuối phân tích vì sao mật mã thất bại trong thực tế. Phụ lục có lời giải bài tập.

## Đọc xong, bạn sẽ học được
- Biết cách chọn đúng primitive (hash, MAC, AES-GCM/ChaCha20-Poly1305, ECDH, chữ ký số) cho từng bài toán bảo mật.
- Phân tích được cách TLS 1.3, Noise và Signal kết hợp các primitive để bảo vệ kênh truyền và tin nhắn.
- Hiểu các cách xác thực người dùng bằng mật khẩu, PAKE, OTP và khoá phần cứng như FIDO2.
- Hiểu nguyên lý của HSM, TPM, TEE, mật mã hậu lượng tử (lattice, chữ ký dựa trên hàm băm) và các kỹ thuật mới như MPC, FHE, zk-SNARK.
- Nhận ra các lỗi hay gặp khi triển khai mật mã: dùng lại nonce, nguồn ngẫu nhiên yếu, timing attack, dùng sai thư viện.
- Nên biết trước: lập trình cơ bản và các khái niệm bảo mật nền tảng; không cần nền toán sâu.
