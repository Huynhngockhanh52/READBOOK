---
stem: Serious Cryptography (2018)
by: claude
model: non-claude
date: 2026-11-14 00:17
---

# Serious Cryptography (2018)

## Lĩnh vực
- Cryptography/Applied Cryptography
- Cryptography/Cryptography Fundamentals
- Cryptography/Cryptographic Protocols & PKI

## Cấp độ
Trung cấp

## Tag
AES, AES-GCM, SHA-3, HMAC, RSA, Diffie–Hellman, ECC, TLS 1.3

## Sách nói về
Đây là sách nhập môn mật mã hiện đại theo hướng thực tế của Jean-Philippe Aumasson (No Starch Press). Sách giải thích các thuật toán hoạt động ra sao, vì sao được coi là an toàn và chúng bị phá như thế nào trong thực tế. Chương nào cũng kết thúc bằng mục "How Things Can Go Wrong", nói về các lỗi thiết kế và triển khai hay gặp.

Phần đầu đặt nền móng: mã hoá, tính ngẫu nhiên và entropy, cách định nghĩa và đo độ an toàn. Phần tiếp theo nói về mật mã đối xứng, gồm block cipher và AES, các chế độ hoạt động, stream cipher, hàm băm (SHA, BLAKE2), MAC/PRF và mã hoá xác thực (GCM, OCB, SIV). Phần cuối chuyển sang mật mã khoá công khai với các bài toán khó, RSA, Diffie–Hellman và đường cong elliptic, rồi khép lại bằng TLS và mật mã lượng tử, hậu lượng tử.

## Đọc xong, bạn sẽ học được
- Hiểu entropy, PRNG, cách đo độ an toàn theo số bit và cách sinh khoá cho đúng.
- Phân tích được cấu trúc AES và các chế độ hoạt động như ECB, CBC, CTR, đồng thời nhận ra các lỗi như dùng lại nonce hay tấn công padding oracle.
- Biết khi nào dùng hàm băm, khi nào dùng MAC (HMAC, CMAC) và khi nào cần mã hoá xác thực như AES-GCM hay SIV.
- Nắm phần toán đằng sau RSA, Diffie–Hellman và đường cong elliptic, cùng các lỗi triển khai thường gặp như khoá yếu, padding sai hay side-channel.
- Hiểu TLS 1.3 ghép các khối mật mã thành một giao thức bảo mật ra sao, và máy tính lượng tử đe doạ mật mã hiện nay đến mức nào.
- Nên biết trước: lập trình cơ bản và chút toán nền (đại số, số học modular); không cần học mật mã trước.
