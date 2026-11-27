---
stem: From Day Zero to Zero Day (2025)
by: claude
model: non-claude
date: 2026-11-14 00:04
---

# From Day Zero to Zero Day (2025)

## Lĩnh vực
- Malware & Reverse Engineering/Vulnerability Research & Exploitation
- Malware & Reverse Engineering/Vulnerability Research & Exploitation/Fuzzing
- Malware & Reverse Engineering/Reverse Engineering/Binary Analysis
- Application & Cloud Security/Secure Coding

## Cấp độ
Trung cấp

## Tag
Taint analysis, CodeQL, Semgrep, Ghidra, Frida, DynamoRIO, Qiling, Coverage-guided fuzzing

## Sách nói về
Sách thực hành về nghiên cứu lỗ hổng zero-day, chia theo ba hướng: đọc mã nguồn, dịch ngược và fuzzing. Chương 0 định nghĩa lỗ hổng, giới thiệu các nhánh của nghiên cứu lỗ hổng và cách chọn mục tiêu. Phần I dùng taint analysis theo cặp source–sink và ánh xạ mã với bề mặt tấn công qua mạng và cục bộ. Phần này có cả leo thang đặc quyền cục bộ, rồi tự động tìm biến thể lỗi bằng AST, CodeQL và Semgrep.

Phần II phân loại các dạng binary như Electron, PyInstaller, Java bytecode và binary bị pack. Sau đó sách tìm source và sink bằng Ghidra và Frida, đo coverage bằng DynamoRIO, giả lập firmware bằng Qiling và dùng symbolic analysis. Phần III đi từ fuzzing nhanh gọn đến coverage-guided fuzzing, rồi mở rộng sang nhiều loại mục tiêu. Chương cuối nói về những việc cần làm sau khi đã tìm ra lỗi.

## Đọc xong, bạn sẽ học được
- Biết cách chọn mục tiêu nghiên cứu và xác định bề mặt tấn công qua mạng và cục bộ, dựa vào mã nguồn và tài liệu tiêu chuẩn kỹ thuật.
- Biết cách lần theo dữ liệu từ source đến sink bằng taint analysis, và viết truy vấn CodeQL/Semgrep để tìm biến thể của một lỗi đã biết.
- Nhận ra dạng của một binary (Electron, PyInstaller, Java bytecode, liên kết tĩnh/động, bị pack) để chọn cách dịch ngược phù hợp.
- Biết cách tìm source và sink trong binary bằng Ghidra, Frida hook và canary string, rồi đo coverage bằng DynamoRIO và giả lập firmware bằng Qiling.
- Tự dựng được fuzzer, từ loại đơn giản đến coverage-guided, cho các mục tiêu thực tế.
- Nên biết trước: lập trình (C/C++, Python), Linux cơ bản và cách một chương trình biên dịch chạy; chưa cần kinh nghiệm nghiên cứu lỗ hổng.
