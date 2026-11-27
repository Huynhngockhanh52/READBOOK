---
stem: Practical Binary Analysis (2018)
by: ban
date: 2026-11-14 01:01
---

# Practical Binary Analysis (2018)

## Lĩnh vực
- Malware & Reverse Engineering/Reverse Engineering/Binary Analysis
- Malware & Reverse Engineering/Malware Analysis

## Cấp độ
Trung cấp

## Tag
Capstone, Dynamic taint analysis, ELF, Intel Pin, Symbolic execution, Triton, x86 assembly, Z3

## Sách nói về
Đây là sách thực hành về phân tích file nhị phân, chủ yếu trên Linux với file ELF x86-64. Sách đi kèm máy ảo có sẵn mã nguồn và bài tập. Phần I giải thích file nhị phân được tạo ra thế nào: quá trình biên dịch C, symbol và stripped binary, định dạng ELF, sơ lược về PE. Cuối phần này người đọc tự viết một binary loader bằng libbfd.

Phần II dùng các công cụ Linux như readelf, nm, strace, ltrace, objdump và gdb để phân tích một file lạ. Phần này cũng giải thích disassembly tĩnh và động, và cách chèn mã vào ELF. Phần III đi vào kỹ thuật nâng cao: tự viết disassembler với Capstone, binary instrumentation với Pin, dynamic taint analysis với libdft, và symbolic execution với Z3 và Triton. Phụ lục có phần học nhanh về x86 assembly.

## Đọc xong, bạn sẽ học được
- Hiểu cấu trúc file ELF (header, section, program header) và PE, và cách hệ điều hành nạp và chạy một file nhị phân.
- Biết cách phân tích một file nhị phân lạ trên Linux bằng file, ldd, xxd, readelf, nm, strings, strace/ltrace, objdump và gdb.
- Biết cách sửa đổi ELF bằng hex editing, dùng LD_PRELOAD để thay đổi hành vi thư viện, và chèn rồi gọi một code section mới.
- Tự xây được công cụ riêng: binary loader bằng libbfd, máy quét ROP gadget bằng Capstone, profiler và công cụ tự động unpack bằng Pin.
- Biết dùng taint analysis với libdft để phát hiện chiếm quyền điều khiển luồng và rò rỉ dữ liệu, và dùng symbolic execution với Z3 và Triton để thực hiện backward slicing và giải ràng buộc.
- Nên biết trước: lập trình C/C++ và Linux cơ bản; biết x86 assembly sẽ dễ theo hơn (phụ lục A có tóm tắt).
