---
stem: Fuzzing Android (2026)
by: claude
model: non-claude
date: 2026-11-14 00:07
---

# Fuzzing Android (2026)

## Lĩnh vực
- Malware & Reverse Engineering/Vulnerability Research & Exploitation/Fuzzing
- Application & Cloud Security/Mobile Application Security
- Operating Systems & Administration/Operating System Internals

## Cấp độ
Trung cấp

## Tag
Android, AOSP, libFuzzer, Syzkaller, Fuzz harness, Binder, Linux kernel, Crash triage

## Sách nói về
Đây là bản đọc sớm (Early Access) về fuzzing nền tảng Android. Mục lục đã đủ 12 chương, nhưng sách chưa phải bản hoàn chỉnh và nội dung còn có thể thay đổi. Phần I giải thích fuzzing là gì, cách chuẩn bị môi trường Android để fuzz, và các công cụ, framework hay dùng.

Phần II điểm qua mô hình bảo mật của Android và cách chọn mục tiêu. Tiếp theo, sách hướng dẫn viết fuzz harness đầu tiên, rồi phân tích crash và phân loại lỗi. Phần III chuyển sang các mục tiêu khó hơn: system service, kernel Android, viết syscall description cho Syzkaller và fuzzing trên máy host. Chương cuối bàn về fuzzing khi có AI hỗ trợ.

## Đọc xong, bạn sẽ học được
- Hiểu nguyên lý fuzzing và biết cách chuẩn bị bản build, thiết bị Android để chạy fuzzer.
- Biết cách phân tích bề mặt tấn công của Android để chọn thành phần đáng fuzz.
- Tự viết được fuzz harness cho một thành phần Android và chạy nó bằng các công cụ fuzzing phổ biến.
- Biết cách phân tích crash, tìm nguyên nhân gốc và phân loại mức độ nghiêm trọng của lỗi.
- Biết cách fuzz system service và kernel Android, gồm tự viết syscall description cho Syzkaller và fuzz trên host thay vì trên thiết bị.
- Nên biết trước: C/C++, Linux và kiến thức cơ bản về kiến trúc Android/AOSP.
