---
stem: The Ghidra Book (2020)
by: claude
model: non-claude
date: 2026-11-14 00:34
---

# The Ghidra Book (2020)

## Lĩnh vực
- Malware & Reverse Engineering/Reverse Engineering/Binary Analysis

## Cấp độ
Trung cấp

## Tag
Ghidra, Disassembly, Decompiler, x86, C++ reversing, Ghidra API, Java, Headless mode

## Sách nói về
Đây là cẩm nang đầy đủ về Ghidra, bộ công cụ dịch ngược mã nguồn mở do NSA phát hành, của tác giả Chris Eagle và Kara Nance. Sách mở đầu bằng lý thuyết disassembly và các nhóm công cụ dịch ngược. Tiếp theo, sách hướng dẫn cài đặt và dùng Ghidra ở mức cơ bản: tạo project, đọc CodeBrowser, di chuyển trong mã, xem stack frame, đổi tên và chú thích, dựng kiểu dữ liệu và struct. Phần này còn có một chương nhập môn dịch ngược C++, cùng các chương về cross-reference và đồ thị hàm.

Phần thứ ba giúp dùng Ghidra hiệu quả hơn. Sách chỉ cách làm việc nhóm qua Ghidra Server, tùy biến công cụ, mở rộng bằng analyzer và Function ID. Người đọc cũng học viết script với Ghidra API, phát triển trong Eclipse với GhidraDev và chạy Ghidra ở chế độ headless. Mục lục kèm theo chỉ đến chương 16. Bản đầy đủ còn các chương về loader, processor module, decompiler, khác biệt giữa trình biên dịch, mã bị làm rối, vá file nhị phân và so sánh phiên bản.

## Đọc xong, bạn sẽ học được
- Hiểu nguyên lý disassembly và biết chọn công cụ phù hợp cho từng bước phân tích file nhị phân.
- Biết cách tạo project, chạy phân tích tự động và đọc kết quả trong CodeBrowser, decompiler, stack frame và cross-reference.
- Biết cách làm disassembly dễ đọc hơn: đổi tên hàm và biến, thêm chú thích, định nghĩa struct, nhận diện cấu trúc C++ như vtable.
- Biết cách dựng Ghidra Server để nhiều người cùng phân tích, và mở rộng Ghidra bằng data type archive và Function ID.
- Tự viết được script Java hoặc Python bằng Ghidra API, phát triển trong Eclipse với GhidraDev và phân tích hàng loạt file ở chế độ headless.
- Nên biết trước: lập trình C cơ bản, đọc được hợp ngữ x86 và nắm sơ lược cấu trúc file thực thi PE/ELF.
