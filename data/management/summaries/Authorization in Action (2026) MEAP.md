---
stem: Authorization in Action (2026) MEAP
by: claude
model: non-claude
date: 2026-11-14 00:00
---

# Authorization in Action (2026) MEAP

## Lĩnh vực
- Defensive Security/Identity, Authentication & Biometrics
- Defensive Security/Security Architecture/Secure System Design

## Cấp độ
Trung cấp

## Tag
Cedar, Policy as Code, RBAC, ABAC, ReBAC, OPA/Rego, OpenFGA, AWS IAM

## Sách nói về
Đây là bản đọc sớm (MEAP V07) của Phil Windley về cách thiết kế và triển khai phân quyền động dựa trên chính sách. Sách chưa hoàn chỉnh: hiện có 12 chương, và chương 12 chưa có phần tổng kết. Các chương đầu đặt nền về digital identity và authentication, gồm các yếu tố xác thực, phương thức xác thực và mô hình tấn công. Tiếp đó là kiến trúc tham chiếu cho authorization.

Phần giữa so sánh mô hình tĩnh (ACL, RBAC) với mô hình động (ReBAC, ABAC, PBAC). Sau đó sách dùng Cedar để viết chính sách cho case study ACME Corp và đối chiếu Cedar với XACML, OPA/Rego, OpenFGA và AWS IAM. Các chương sau bàn về policy as code, kiểm thử chính sách, phân quyền cho API/microservices và nguồn dữ liệu ngữ cảnh (PIP, tín hiệu, caching, thu hồi). Phụ đề có nhắc Zero Trust, SaaS và AI agent, nhưng bản này chưa có chương nào riêng về các chủ đề đó.

## Đọc xong, bạn sẽ học được
- Phân biệt authentication với authorization, hiểu vai trò của digital identity và các mô hình tấn công vào authentication.
- Hiểu kiến trúc tham chiếu cho authorization (PEP, PDP, PIP…) và cách Cedar đánh giá chính sách theo mô hình PARC.
- So sánh ACL, RBAC, ReBAC, ABAC và PBAC để chọn mô hình phân quyền hợp với từng tình huống.
- Biết cách viết chính sách Cedar: mô hình hoá schema trước, dùng policy template, thêm ràng buộc toàn cục, và hiểu Cedar khác OPA/Rego, OpenFGA, XACML, AWS IAM ở đâu.
- Biết cách áp dụng policy as code, kiểm thử chính sách và thiết kế phân quyền cho microservices lẫn API mở cho bên thứ ba.
- Nên biết trước: kinh nghiệm cơ bản về hệ thống định danh, authentication/access control và kiến trúc phần mềm; phần Zero Trust, SaaS và AI agent chưa có trong bản này.
