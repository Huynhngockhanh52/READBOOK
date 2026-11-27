---
stem: Elliptic Curve Cryptography for Developers (2025)
by: claude
model: non-claude
date: 2026-11-13 20:45
---

# Elliptic Curve Cryptography for Developers (2025)

## Lĩnh vực
- Cryptography/Applied Cryptography
- Cryptography/Cryptography Fundamentals

## Cấp độ
Trung cấp

## Tag
ECDH, ECDSA, Pairing, BLS signature, Zero-knowledge proof, Finite field, C, GMP

## Sách nói về
Đây là sách thực hành về mật mã đường cong elliptic (ECC) dành cho lập trình viên. Sách đi từ nền tảng toán học đến mật mã dựa trên pairing. Mọi thuật toán đều có mã C minh hoạ, dùng thư viện GMP và công cụ PARI/gp. Phần 1 bắt đầu với số học trường hữu hạn và phép toán trên nhóm điểm của đường cong. Sau đó phần này trình bày trao đổi khoá, chữ ký số trên trường nguyên tố và cách tìm đường cong an toàn cho mật mã.

Phần 2 là phần chuyển tiếp về đa thức trên trường hữu hạn: phép nhân, luỹ thừa, phép chia theo thuật toán Euclid, cách tạo đa thức bất khả quy và lấy căn bậc hai. Phần 3 dựng đường cong trên trường mở rộng và tìm đường cong có embedding degree thấp. Tiếp theo là định nghĩa Weil pairing, Tate pairing và ứng dụng vào chữ ký đa bên BLS và zero knowledge.

## Đọc xong, bạn sẽ học được
- Hiểu số học trường hữu hạn và vì sao các điểm trên đường cong elliptic tạo thành nhóm, gồm cả cách tính thặng dư bậc hai và căn bậc hai mod p.
- Biết cách tự viết trao đổi khoá và chữ ký số trên đường cong elliptic bằng C với GMP.
- Biết cách đánh giá và tìm đường cong elliptic phù hợp cho mật mã, kể cả đường cong có embedding degree thấp dùng cho pairing.
- Tự viết được các phép toán đa thức trên trường hữu hạn và trường mở rộng.
- Hiểu và tính được Weil pairing, Tate pairing, rồi dùng chúng để làm chữ ký đa bên BLS và chứng minh zero knowledge.
- Nên biết trước: lập trình C, số học modulo và đại số cơ bản.
