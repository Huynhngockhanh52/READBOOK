---
stem: Building Secure and Reliable Systems (2020)
by: claude
model: non-claude
date: 2026-11-13 20:43
---

# Building Secure and Reliable Systems (2020)

## Lĩnh vực
- Defensive Security/Security Architecture/Secure System Design
- Cloud & DevOps/SRE & Observability
- Digital Forensics & Incident Response/Incident Response
- Application & Cloud Security/DevSecOps & Supply Chain Security

## Cấp độ
Trung cấp

## Tag
SRE, Least privilege, Safe proxy, DoS mitigation, Fuzzing, Software supply chain, Disaster recovery, Security culture

## Sách nói về
Đây là cẩm nang do các kỹ sư bảo mật và SRE của Google viết (O'Reilly, 2020). Sách cho rằng phải tính đến bảo mật và độ tin cậy cùng lúc, trong suốt vòng đời hệ thống. Phần mở đầu phân tích chỗ hai lĩnh vực gặp nhau và cách hiểu đối thủ.

Phần thiết kế bàn về đánh đổi khi thiết kế, đặc quyền tối thiểu, thiết kế dễ hiểu, khả năng chống chịu, khả năng phục hồi và chống DoS. Phần triển khai đi qua viết, kiểm thử, triển khai code và điều tra hệ thống, kèm tình huống thực tế về xây dựng một CA công khai. Hai phần cuối nói về lập kế hoạch thảm hoạ, quản lý khủng hoảng, phục hồi sau sự cố, rồi vai trò và văn hoá tổ chức.

## Đọc xong, bạn sẽ học được
- Hiểu bảo mật và độ tin cậy có chung những nguyên lý nào (CIA, tính đơn giản, khả năng phục hồi) và biết cân nhắc đánh đổi giữa hai bên khi thiết kế.
- Biết cách áp dụng đặc quyền tối thiểu, safe proxy và thiết kế dễ hiểu để thu hẹp bề mặt tấn công và giảm lỗi vận hành.
- Biết cách thiết kế hệ thống chịu lỗi và phục hồi được: chia vùng ảnh hưởng, giảm chức năng có kiểm soát khi quá tải, rollback an toàn, và giảm thiểu tấn công DoS.
- Biết cách bảo vệ quy trình viết, kiểm thử và triển khai code bằng framework an toàn, fuzzing, code review và kiểm soát nguồn gốc bản build (binary provenance).
- Biết cách lập kế hoạch thảm hoạ, điều phối ứng phó khủng hoảng, điều tra bằng log và khôi phục hệ thống sau sự cố.
- Nên biết trước: kinh nghiệm phát triển hoặc vận hành phần mềm, hiểu cơ bản về hệ thống phân tán và bảo mật.
