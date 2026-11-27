---
stem: Practical Forensic Imaging (2016)
by: claude
model: non-claude
date: 2026-11-20 10:45
---

# Practical Forensic Imaging (2016)

## Lĩnh vực
- Digital Forensics & Incident Response/Computer Forensics/Forensic Toolkits
- Operating Systems & Administration/Linux & Shell

## Cấp độ
Trung cấp

## Tag
dd, dc3dd, libewf, SquashFS, Write blocker, HPA/DCO, ddrescue, Sleuth Kit

## Sách nói về
Sách thực hành về thu nhận ảnh pháp chứng (forensic imaging) bằng công cụ mã nguồn mở trên dòng lệnh Linux. Sách chỉ bàn khâu thu thập và bảo quản chứng cứ, không đi vào phân tích. Phần đầu nói về phương tiện lưu trữ và chuẩn giao tiếp, cách Linux kernel quản lý thiết bị, cùng các định dạng ảnh raw, EWF, AFF và SquashFS.

Phần chính đi theo quy trình: chuẩn bị và chặn ghi, gắn ổ cần thu, mở vùng ẩn HPA/DCO; tạo ảnh bằng dd và định dạng pháp chứng, băm và ký chứng cứ, xử lý ổ lỗi, thu qua mạng và RAID. Các chương cuối bàn về nén, chia, chuyển đổi, mã hoá ảnh, truy cập ảnh VM, ổ mã hoá và trích xuất phân vùng.

## Đọc xong, bạn sẽ học được
- Hiểu nguyên tắc pháp chứng postmortem và cách loại phương tiện lưu trữ, chuẩn giao tiếp (SATA, NVMe, USB…) ảnh hưởng tới việc thu nhận.
- Biết cách gắn ổ nghi vấn qua write blocker, truy vấn thông tin ổ, phát hiện và truy cập vùng ẩn HPA/DCO, xử lý mật khẩu ATA và ổ tự mã hoá.
- Biết cách tạo ảnh bằng dd, dc3dd, ewfacquire hoặc SquashFS, rồi băm, ký và đóng dấu thời gian để chứng minh ảnh còn nguyên vẹn.
- Biết cách xử lý ổ có sector lỗi bằng ddrescue, thu ảnh qua mạng và từ hệ RAID nhiều đĩa.
- Biết cách nén, chia, chuyển đổi, mã hoá và kiểm tra ảnh; mở ảnh VM và hệ thống tệp mã hoá (BitLocker, LUKS…); trích xuất từng phân vùng để phân tích riêng.
- Nên biết trước: dòng lệnh Linux cơ bản, khái niệm phân vùng và hệ thống tệp; phần phân tích chứng cứ cần đọc thêm sách pháp chứng khác.
