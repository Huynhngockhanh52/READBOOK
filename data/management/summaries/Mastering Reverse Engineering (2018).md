---
stem: Mastering Reverse Engineering (2018)
by: claude
model: non-claude
date: 2026-11-14 00:27
---

# Mastering Reverse Engineering (2018)

## Lĩnh vực
- Malware & Reverse Engineering/Reverse Engineering/Binary Analysis
- Malware & Reverse Engineering/Malware Analysis/Windows Malware

## Cấp độ
Trung cấp

## Tag
x86 Assembly, IDA Pro, x64dbg, radare2, Unpacking, Anti-debugging, Obfuscation, Sandbox

## Sách nói về
Đây là sách thực hành về dịch ngược phần mềm, ví dụ chủ yếu lấy từ malware. Phần đầu nói về quy trình reverse engineering và cách dựng lab phân tích an toàn. Tiếp theo, sách giải thích cách malware ẩn mình và duy trì persistence qua filesystem và registry. Sau đó sách ôn lại hợp ngữ x86 và giới thiệu các nhóm công cụ: disassembler, debugger, decompiler, công cụ mạng và sandbox tự động.

Phần sau áp dụng các công cụ này trên Linux và Windows, có dùng ảo hoá và giả lập. Sách cũng đi sâu vào obfuscation, packer và unpacking, dump tiến trình từ bộ nhớ, cùng các mẹo anti-debugging, anti-VM và anti-emulation. Chương 12 dịch ngược trọn vẹn một file thực thi Windows.

## Đọc xong, bạn sẽ học được
- Biết cách dựng lab phân tích an toàn bằng máy ảo và làm theo quy trình reverse engineering, từ phân tích tĩnh, phân tích động đến viết báo cáo.
- Đọc được hợp ngữ x86 và lần theo luồng chương trình bằng disassembler và debugger như IDA Pro, x64dbg, radare2.
- Nhận ra cách malware tự khởi động lại trên Windows (Run keys, Image File Execution Options) và tìm được thành phần ẩn trong filesystem, registry, bộ nhớ.
- Biết cách nhận ra dữ liệu bị mã hoá hoặc obfuscation, unpack file đã bị pack và dump tiến trình từ bộ nhớ.
- Phát hiện và vượt qua các mẹo anti-debugging, anti-VM, anti-emulation, anti-dumping khi phân tích mẫu độc hại.
- Nên biết trước: lập trình C cơ bản và cách hệ điều hành Windows/Linux hoạt động; biết sơ qua về malware sẽ giúp đọc nhanh hơn.
