---
stem: The Joy of Cryptography (2024)
by: claude
model: non-claude
date: 2026-11-14 00:19
---

# The Joy of Cryptography (2024)

## Lĩnh vực
- Cryptography/Cryptography Fundamentals

## Cấp độ
Trung cấp

## Tag
Provable security, Shamir Secret Sharing, PRF, Block cipher, CCA security, AEAD, RSA, Diffie-Hellman

## Sách nói về
Đây là giáo trình mật mã bậc đại học của Mike Rosulek (Oregon State University), phát hành miễn phí theo giấy phép Creative Commons. Sách dạy nền tảng của provable security, tức là cách định nghĩa hình thức thế nào là an toàn và chứng minh một sơ đồ đạt định nghĩa đó. Sách không hướng dẫn chọn thuật toán hay dùng thư viện, phần mềm cụ thể nào. Sau phần ôn ký hiệu và toán rời rạc, sách đi qua one-time pad, nguyên lý Kerckhoffs, kỹ thuật hybrid và chia sẻ bí mật Shamir.

Phần mật mã đối xứng đi từ bài toán khó tính toán lên PRG, PRF, block cipher, bảo mật CPA, các chế độ hoạt động, tấn công padding oracle và CCA, MAC, hàm băm, rồi đến AEAD/GCM. Các chương cuối trình bày RSA và chữ ký số, Diffie-Hellman, ElGamal và mã hoá lai (hybrid encryption).

## Đọc xong, bạn sẽ học được
- Biết cách viết định nghĩa bảo mật hình thức dựa trên tính không phân biệt được (indistinguishability) và chứng minh an toàn bằng kỹ thuật hybrid.
- Biết cách chỉ ra một sơ đồ không an toàn bằng tấn công cụ thể, như padding oracle hay length-extension.
- Phân biệt được các mức CPA, CCA, AE/AEAD và giải thích vì sao Encrypt-then-MAC hay GCM đạt được các mức đó.
- Tự xây dựng được sơ đồ chia sẻ bí mật Shamir dựa trên nội suy đa thức.
- Hiểu cơ sở toán học của RSA, CRT, Diffie-Hellman, bài toán DDH và ElGamal.
- Nên biết trước: toán rời rạc (số học modulo, xác suất rời rạc, tổ hợp), các kỹ thuật chứng minh và thuật toán cơ bản.
