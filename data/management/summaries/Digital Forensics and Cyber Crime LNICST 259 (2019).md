---
stem: Digital Forensics and Cyber Crime LNICST 259 (2019)
by: claude
model: non-claude
date: 2026-11-14 00:19
---

# Digital Forensics and Cyber Crime LNICST 259 (2019)

## Lĩnh vực
- Digital Forensics & Incident Response/Forensics Research & Standards
- Digital Forensics & Incident Response/Computer Forensics
- Digital Forensics & Incident Response/Mobile Forensics/Android Forensics

## Cấp độ
Chuyên sâu

## Tag
Memory carving, Filesystem data hiding, Cryptowallet, AndroParse, Ransomware, ISO/IEC 27043, SSD, Steam

## Sách nói về
Đây là kỷ yếu hội nghị ICDF2C lần thứ 10 (EAI, 2018), in trong loạt LNICST tập 259. Sách gồm các bài báo nghiên cứu đã qua bình duyệt, không phải giáo trình. Mục lục có 9 bài, chia thành bốn nhóm.

Nhóm carving và giấu dữ liệu có hai bài: một bài phát hiện hàm tuyến tính để carving bộ nhớ, một bài về framework fishy để giấu dữ liệu trong filesystem. Nhóm Android phân tích các ứng dụng ví tiền mã hoá kèm một trojan proof-of-concept, và giới thiệu AndroParse để trích xuất đặc trưng ứng dụng. Nhóm forensic readiness gồm framework điều tra ransomware theo ISO/IEC 27043, pháp y một game online trên Steam và mô hình điều tra gián điệp công nghiệp. Nhóm cuối bàn về pháp y SSD và cách liên kết các ổ đĩa qua phân bố artifact và metadata.

## Đọc xong, bạn sẽ học được
- Hiểu cách dùng phát hiện hàm tuyến tính (linear function detection) để carving bộ nhớ, và các kỹ thuật giấu dữ liệu trong filesystem mà framework fishy hiện thực.
- Biết cách phân tích ứng dụng ví tiền mã hoá trên Android để tìm dữ liệu còn sót lại và điểm yếu mà trojan có thể khai thác, cũng như cách AndroParse trích xuất đặc trưng từ ứng dụng.
- Hiểu cách dựng một framework forensic readiness cho điều tra ransomware và đối chiếu nó với tiêu chuẩn ISO/IEC 27043.
- Nắm được quy trình thu thập artifact từ game online trên Steam, cùng mô hình phân loại file, ánh xạ bằng chứng và kiểm tra bằng chứng đã đủ hay chưa trong vụ gián điệp công nghiệp.
- Hiểu vì sao các đặc tính của SSD gây khó cho việc khôi phục dữ liệu, và cách đo mức liên kết giữa các ổ đĩa dựa trên phân bố artifact và metadata.
- Nên biết trước: nền tảng pháp y số (filesystem, thu thập và phân tích bằng chứng), kiến thức Android cơ bản và quen đọc bài báo khoa học. Mỗi bài là một nghiên cứu riêng nên không dạy lại từ đầu.
