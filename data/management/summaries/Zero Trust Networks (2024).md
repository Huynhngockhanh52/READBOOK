---
stem: Zero Trust Networks (2024)
by: claude
model: non-claude
date: 2026-11-14 00:26
---

# Zero Trust Networks (2024)

## Lĩnh vực
- Defensive Security/Security Architecture/Zero Trust & Segmentation
- Defensive Security/Identity, Authentication & Biometrics
- Cryptography/Cryptographic Protocols & PKI

## Cấp độ
Trung cấp

## Tag
BeyondCorp, Policy engine, mTLS, IPsec, TPM, MFA, CASB, Least privilege

## Sách nói về
Đây là ấn bản thứ hai (2024) của cuốn sách về cách thiết kế mạng Zero Trust, viết cho kỹ sư mạng, kỹ sư bảo mật và người thiết kế hệ thống. Sách mở đầu bằng việc giải thích vì sao mô hình vành đai (perimeter) không còn đủ an toàn. Tiếp theo là mô hình mối đe doạ, xác thực mạnh, PKI và đặc quyền tối thiểu. Sau đó sách mô tả kiến trúc phân quyền gồm điểm thực thi, policy engine và trust engine.

Phần giữa lần lượt bàn cách tạo dựng niềm tin cho thiết bị, danh tính, ứng dụng (từ mã nguồn, build đến runtime) và lưu lượng mạng. Các chương cuối hướng dẫn triển khai qua hai case study là Google BeyondCorp và PagerDuty. Chương kết đứng ở góc nhìn kẻ tấn công để chỉ ra những điểm yếu còn lại.

## Đọc xong, bạn sẽ học được
- Hiểu vì sao mô hình vành đai thất bại và các nguyên tắc cốt lõi của Zero Trust: không tin vào vị trí mạng, xác thực mọi kết nối, cấp đặc quyền tối thiểu.
- Biết cách thiết kế kiến trúc phân quyền gồm điểm thực thi, policy engine, trust engine và kho dữ liệu, dựa trên điểm tin cậy thay đổi liên tục.
- Biết cách tạo dựng và làm mới niềm tin cho thiết bị (TPM, quản lý inventory) và danh tính (MFA, xác thực ngoài băng, phân quyền theo nhóm).
- Biết cách bảo vệ ứng dụng suốt pipeline từ mã nguồn, build, phân phối đến runtime, và chọn giao thức như mTLS, IPsec để xác thực lưu lượng, kể cả trên cloud.
- Lập được lộ trình chuyển mạng hiện có sang Zero Trust theo mẫu BeyondCorp và PagerDuty, đồng thời nhận ra các hướng tấn công còn lại nhắm vào mô hình này.
- Nên biết trước: kiến thức cơ bản về mạng TCP/IP, TLS/PKI và quản trị hệ thống.
