---
stem: Linux Kernel Debugging (2022)
by: claude
model: non-claude
date: 2026-11-20 10:41
---

# Linux Kernel Debugging (2022)

## Lĩnh vực
- Operating Systems & Administration/Operating System Internals
- Software Engineering/Programming Languages/C & C++

## Cấp độ
Chuyên sâu

## Tag
printk, Kprobes, eBPF, KASAN, KCSAN, ftrace, Kernel Oops, LTTng

## Sách nói về
Sách thực hành chuyên sâu về gỡ lỗi nhân Linux và driver, gồm ba phần. Phần đầu nêu vài sự cố phần mềm có thật (Ariane 5, Mars Pathfinder…). Sau đó sách hướng dẫn dựng môi trường trên máy ảo với hai bản kernel tự build là production và debug, rồi phân loại bug và các cách tiếp cận gỡ lỗi kernel.

Phần hai là trọng tâm của sách. Nó bắt đầu với instrumentation bằng printk, dynamic debug và kprobes, có dùng kèm perf và eBPF. Tiếp theo là bắt lỗi bộ nhớ bằng KASAN, UBSAN, SLUB debug và kmemleak, rồi giải mã Oops, kể cả trên ARM qua netconsole. Phần này kết thúc với lỗi khoá và data race bằng KCSAN. Phần ba nói về tracing bằng ftrace, trace-cmd, KernelShark, LTTng và Trace Compass, cùng cách xử lý kernel panic, lockup và hung task.

## Đọc xong, bạn sẽ học được
- Tự dựng và cấu hình một kernel debug riêng bên cạnh kernel production để gỡ lỗi.
- Biết cách chèn printk, bật dynamic debug và đặt kprobe/kretprobe, hoặc dùng perf và eBPF, để theo dõi hàm trong kernel.
- Phát hiện và phân tích lỗi bộ nhớ kernel (out-of-bounds, use-after-free, rò rỉ) bằng KASAN, UBSAN, SLUB debug và kmemleak.
- Giải mã kernel Oops để tìm dòng mã gây lỗi; viết panic handler riêng và dùng các bộ phát hiện lockup, hung task, workqueue stall.
- Tìm data race bằng KCSAN và theo vết luồng thực thi kernel bằng ftrace, trace-cmd, KernelShark hoặc LTTng.
- Nên biết trước: lập trình C, cách viết module kernel và driver Linux cơ bản, cách tự build kernel.
