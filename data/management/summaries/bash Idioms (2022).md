---
stem: bash Idioms (2022)
by: claude
model: non-claude
date: 2026-11-14 00:08
---

# bash Idioms (2022)

## Lĩnh vực
- Operating Systems & Administration/Linux & Shell

## Cấp độ
Trung cấp

## Tag
Bash, Shell scripting, Parameter expansion, getopts, Associative array, Bash strict mode, jq, Style guide

## Sách nói về
Cuốn sách thực hành ngắn của O'Reilly, do Carl Albing và JP Vossen viết. Sách giải thích các "idiom" của bash, tức những cách viết gọn, đặc trưng nhưng khó đọc. Sách chỉ cách đọc hiểu chúng và cách viết lại cho dễ bảo trì. Chương nào cũng kết thúc bằng phần tóm tắt về phong cách và độ dễ đọc.

Các chương đầu nói về điều kiện kiểu "big if", vòng lặp, `case` và wrapper script, parameter expansion, command substitution, phép tính số học, hàm và `printf`, mảng và hash. Phần sau nói về xử lý tham số dòng lệnh, đọc file với `$IFS`, strict mode, exit code, `trap` và here-document. Chương 10 gom các mẹo dùng hằng ngày như prompt, readline, `jq`, `logger`, debug và unit test. Chương cuối hướng dẫn tự xây style guide.

## Đọc xong, bạn sẽ học được
- Đọc hiểu được các idiom bash khó như `[[ ]] && … || …`, `${var:-default}`, `${var##*/}` và command substitution.
- Biết cách dùng `case`, vòng lặp `for`/`while`/`until`, mảng và associative array để viết script gọn, quote đúng và xử lý đúng dấu cách.
- Biết cách xử lý tham số dòng lệnh bằng `getopts`, kể cả tham số dài, và thêm các tùy chọn help, debug, verbose, version cho script.
- Viết được script an toàn hơn với unofficial strict mode, exit code, `trap`, here-document và here-string.
- Biết cách gỡ lỗi, viết unit test cho bash và tự xây style guide về cách đặt tên, comment và độ dễ đọc.
- Nên biết trước: dùng được dòng lệnh Linux và đã viết vài script bash đơn giản.
