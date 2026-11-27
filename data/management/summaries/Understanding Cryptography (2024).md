---
stem: Understanding Cryptography (2024)
by: claude
model: non-claude
date: 2026-11-14 00:21
---

# Understanding Cryptography (2024)

## Lĩnh vực
- Cryptography/Cryptography Fundamentals
- Cryptography/Applied Cryptography

## Cấp độ
Cơ bản

## Tag
AES, DES, RSA, Elliptic Curve Cryptography, Diffie–Hellman, Stream cipher, Block cipher modes, Digital signature

## Sách nói về
Đây là bản thứ hai (2024) của một giáo trình nhập môn mật mã học, được nhiều trường đại học dùng làm sách giáo khoa. Sách chọn các thuật toán đang dùng trong thực tế và chỉ đưa vào lượng toán vừa đủ. Cuối mỗi chương có phần tóm tắt bài học và bài tập.

Phần mật mã đối xứng bắt đầu từ mật mã cổ điển và số học modulo. Tiếp theo là stream cipher dùng thanh ghi dịch, rồi DES, AES (kèm phần giới thiệu trường Galois), các mode of operation và cách tăng độ an toàn của block cipher. Phần mật mã khóa công khai trình bày lý thuyết số cần thiết, RSA (gồm padding, key encapsulation và các kiểu tấn công), Diffie–Hellman, Elgamal, mật mã đường cong elliptic và chữ ký số. Các chương cuối bàn về hàm băm, MAC, thiết lập khóa và mật mã hậu lượng tử.

## Đọc xong, bạn sẽ học được
- Hiểu cấu trúc bên trong của DES, AES và các stream cipher dựa trên LFSR, kể cả phép tính trên trường Galois GF(2^8).
- Biết chọn đúng mode of operation để vừa mã hóa vừa xác thực dữ liệu, và biết cách dùng nhiều lần mã hóa hoặc key whitening để tăng độ an toàn của block cipher.
- Tự tính được quá trình sinh khóa, mã hóa và giải mã RSA bằng square-and-multiply, và hiểu vì sao RSA bắt buộc phải có padding.
- Hiểu bài toán logarit rời rạc và áp dụng nó vào Diffie–Hellman, Elgamal và phép cộng điểm trên đường cong elliptic.
- Phân tích được độ an toàn của một hệ mật: vét cạn khóa, các tấn công lên RSA và DH, cách chọn độ dài khóa phù hợp.
- Nên biết trước: toán đại học cơ bản; không cần biết trước về mật mã.
