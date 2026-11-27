---
stem: Hacking Cryptography (2023) MEAP
by: claude
model: non-claude
date: 2026-11-14 00:01
---

# Hacking Cryptography (2023) MEAP

## Lĩnh vực
- Cryptography/Cryptanalysis & Attacks
- Cryptography/Applied Cryptography

## Cấp độ
Trung cấp

## Tag
Mersenne Twister, Dual_EC_DRBG, LFSR, RC4, Padding Oracle, BEAST, RSA

## Sách nói về
Đây là bản đọc sớm (MEAP V07) về cách phá mật mã bằng lỗi triển khai, không phải bằng tấn công vào lý thuyết toán học. Bản này mới có 7 chương nên sách chưa hoàn chỉnh. Phần mở đầu phân biệt tấn công lý thuyết với tấn công vào cài đặt. Tiếp theo là hai chương về bộ sinh số ngẫu nhiên: vai trò và các loại RNG, rồi tự cài đặt và khai thác Mersenne Twister và Dual_EC_DRBG.

Các chương sau lần lượt nói về stream cipher (LFSR, RC4 và bảo mật Wi-Fi) và block cipher (confusion/diffusion, padding, các mode hoạt động, padding oracle, BEAST). Sau đó đến hàm băm, các thuộc tính an toàn và các kiểu tấn công vào hàm băm. Chương cuối nói về mật mã khoá công khai: nền tảng toán học, các loại hệ thống và cách khai thác RSA.

## Đọc xong, bạn sẽ học được
- Phân biệt được tấn công vào lý thuyết mật mã với tấn công vào cài đặt, và hiểu vì sao lỗi triển khai là mục tiêu chính của kẻ tấn công.
- Hiểu vì sao RNG dựa trên Mersenne Twister không an toàn cho mật mã, biết cách khôi phục trạng thái để đoán số tiếp theo, và hiểu cơ chế backdoor trong Dual_EC_DRBG.
- Hiểu cấu trúc LFSR và RC4, và vì sao dùng RC4 sai cách làm sụp đổ bảo mật Wi-Fi.
- Biết cách thực hiện padding oracle attack và hiểu cách BEAST khai thác mode hoạt động của block cipher.
- Nắm các thuộc tính an toàn của hàm băm và các dạng tấn công; hiểu toán học phía sau RSA và những lỗi cài đặt RSA thường bị khai thác.
- Nên biết trước: lập trình cơ bản để đọc code ví dụ và toán số học modulo cơ bản; các chương còn lại chưa phát hành trong bản MEAP này.
