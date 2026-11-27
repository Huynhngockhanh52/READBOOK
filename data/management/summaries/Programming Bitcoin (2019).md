---
stem: Programming Bitcoin (2019)
by: claude
model: non-claude
date: 2026-11-14 00:17
---

# Programming Bitcoin (2019)

## Lĩnh vực
- Blockchain & Cryptocurrency/Bitcoin & Lightning Network
- Cryptography/Applied Cryptography

## Cấp độ
Trung cấp

## Tag
Python, Elliptic Curve, ECDSA, secp256k1, Bitcoin Script, P2SH, Proof-of-Work, Testnet

## Sách nói về
Đây là sách thực hành của Jimmy Song (O'Reilly). Sách dạy Bitcoin bằng cách cho người đọc tự viết một thư viện Bitcoin bằng Python từ đầu, mỗi chương đều có bài tập. Phần đầu xây nền toán học: trường hữu hạn, rồi đường cong elliptic. Sau đó sách ghép hai phần này thành mật mã đường cong elliptic trên secp256k1, gồm khoá công khai và chữ ký ECDSA.

Tiếp theo, sách chuyển sang cách tuần tự hoá dữ liệu (SEC, DER, Base58) và cấu trúc giao dịch. Sách giải thích ngôn ngữ Script qua các mẫu p2pk, p2pkh, multisig và p2sh. Sau đó là cách tạo và xác thực giao dịch trên testnet, cuối cùng là block header và proof-of-work. Mục lục kèm theo chỉ đến chương 9. Bản đầy đủ còn có các chương về giao thức mạng, SPV, Bloom filter và SegWit.

## Đọc xong, bạn sẽ học được
- Tự cài đặt được phép toán trên trường hữu hạn và đường cong elliptic, đến cả phép nhân vô hướng trên secp256k1.
- Biết cách sinh khoá, ký và xác minh chữ ký ECDSA, rồi tuần tự hoá khoá và chữ ký theo SEC, DER và Base58 để tạo địa chỉ Bitcoin.
- Phân tích được một giao dịch Bitcoin thô: version, input, output, locktime và cách tính phí.
- Hiểu cách Script chạy trên stack và tự viết được bộ thực thi cho p2pk, p2pkh, multisig và p2sh.
- Tự tạo, ký và gửi được giao dịch trên testnet, đồng thời kiểm tra được block header và proof-of-work.
- Nên biết trước: lập trình Python ở mức khá và đại số phổ thông. Không cần biết trước về mật mã hay Bitcoin.
