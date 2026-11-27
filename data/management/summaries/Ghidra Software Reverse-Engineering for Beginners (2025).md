---
stem: Ghidra Software Reverse-Engineering for Beginners (2025)
by: claude
model: non-claude
date: 2026-11-14 00:10
---

# Ghidra Software Reverse-Engineering for Beginners (2025)

## Lĩnh vực
- Malware & Reverse Engineering/Reverse Engineering/Binary Analysis
- Malware & Reverse Engineering/Malware Analysis
- Malware & Reverse Engineering/Vulnerability Research & Exploitation

## Cấp độ
Trung cấp

## Tag
Ghidra, Java, Python, Headless Analyzer, BSim, P-Code, Binary diffing, Buffer overflow

## Sách nói về
Đây là ấn bản thứ hai (2025) của một sách thực hành về dịch ngược phần mềm bằng Ghidra, công cụ mã nguồn mở của NSA. Phần 1 kể lịch sử Ghidra từ vụ rò rỉ Vault 7 và so sánh nó với IDA. Sau đó sách hướng dẫn viết script tự động hoá, dựng môi trường để debug Ghidra (có phân tích lỗ hổng RCE của debug mode) và phát triển extension.

Phần 2 áp dụng Ghidra vào phân tích malware, có cả ransomware: tìm dấu hiệu độc hại, viết script Java/Python để deobfuscate và chạy Headless Analyzer. Phần 3 chuyển sang phân tích nhị phân, gồm binary diffing với BSim, tìm lỗi memory corruption, khai thác stack buffer overflow và tự động hoá audit bằng P-Code. Phần 4 mở rộng Ghidra bằng plugin, loader cho định dạng nhị phân mới và processor module.

## Đọc xong, bạn sẽ học được
- Biết cách dùng Ghidra và viết script Java/Python để tự động hoá việc dịch ngược, kể cả phân tích hàng loạt binary bằng Headless Analyzer.
- Biết cách dựng môi trường debug Ghidra và tự viết extension, plugin cho Ghidra.
- Phân tích được mẫu malware: tìm dấu hiệu độc hại, mổ xẻ các đoạn mã quan trọng và deobfuscate bằng script.
- Biết cách dùng BSim và so sánh hàm để tìm hàm giống nhau và phát hiện đoạn mã đã vá, phục vụ nghiên cứu lỗ hổng.
- Tìm được lỗ hổng memory corruption, khai thác stack buffer overflow đơn giản và dùng P-Code để tự động rà soát các lời gọi hàm nguy hiểm như sscanf.
- Nên biết trước: lập trình Java hoặc Python và có kinh nghiệm phát triển phần mềm; biết cơ bản C và assembly sẽ giúp theo dễ hơn.
