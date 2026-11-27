---
stem: Hacking Cryptography (2025)
by: claude
model: non-claude
date: 2026-11-14 00:05
---

# Hacking Cryptography (2025)

## Lĩnh vực
- Cryptography/Cryptanalysis & Attacks
- Cryptography/Applied Cryptography
- Application & Cloud Security/Secure Coding

## Cấp độ
Trung cấp

## Tag
Python, Mersenne Twister, RC4, Padding oracle, Length-extension attack, RSA, ECDSA, Timing attack

## Sách nói về
Đây là sách thực hành về cách tấn công các bản cài đặt mật mã, không đi sâu vào việc phá lý thuyết toán học. Mỗi chương giải thích một thành phần mật mã, tự cài đặt nó, rồi khai thác lỗi. Sách mở đầu bằng việc phân biệt tấn công vào lý thuyết với tấn công vào bản cài đặt. Tiếp theo là bộ sinh số ngẫu nhiên (Mersenne Twister, backdoor trong Dual_EC_DRBG) và stream cipher (LFSR, RC4 trong bảo mật Wi-Fi). Phần block cipher bàn về padding, mode of operation, padding oracle và tấn công BEAST.

Các chương sau đi qua hash function, MAC (length-extension, collision, HMAC), mật mã khoá công khai với các cách khai thác RSA, và chữ ký số gồm ECDSA và tấn công Bleichenbacher e = 3. Chương cuối tổng hợp hướng dẫn và lỗi thường gặp khi cài đặt mật mã.

## Đọc xong, bạn sẽ học được
- Phân biệt được tấn công vào lý thuyết mật mã với tấn công vào bản cài đặt, và hiểu vì sao lỗi thực tế thường nằm ở phần cài đặt.
- Biết cách khôi phục trạng thái và dự đoán đầu ra của RNG dùng Mersenne Twister, và hiểu backdoor trong Dual_EC_DRBG hoạt động thế nào.
- Tự thực hiện được tấn công padding oracle trên block cipher và tấn công length-extension trên secret-prefix MAC.
- Phân tích và khai thác được điểm yếu của RSA dạng sách giáo khoa, ECDSA, và giả mạo chữ ký RSA bằng tấn công Bleichenbacher e = 3.
- Áp dụng được các nguyên tắc cài đặt an toàn: dùng nguồn ngẫu nhiên tốt, viết mã constant-time để chống timing attack, quản lý bộ nhớ và kiểu dữ liệu chặt chẽ, dùng HMAC thay cho MAC tự chế.
- Nên biết trước: lập trình cơ bản (ví dụ trong sách chủ yếu dùng Python) và một chút số học modulo.
