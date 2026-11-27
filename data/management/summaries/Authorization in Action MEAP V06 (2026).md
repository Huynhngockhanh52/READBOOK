---
stem: Authorization in Action MEAP V06 (2026)
by: claude
model: non-claude
date: 2026-11-20 10:30
---

# Authorization in Action MEAP V06 (2026)

## Lĩnh vực
- Defensive Security/Identity, Authentication & Biometrics
- Defensive Security/Security Architecture/Secure System Design
- Offensive Security/Web Application Security/API Security

## Cấp độ
Trung cấp

## Tag
Cedar, Policy as Code, RBAC, ABAC, ReBAC, OPA/Rego, OpenFGA, XACML

## Sách nói về
Đây là bản đọc sớm (MEAP V06) của Phil Windley về phân quyền động dựa trên chính sách (policy-based access control). Sách chưa hoàn chỉnh: hiện có 12 chương, chương 12 còn dang dở. Phần về SaaS và AI agent nêu ở phụ đề cũng chưa xuất hiện. Sách mở đầu bằng định danh số và xác thực, gồm các yếu tố, phương thức và mô hình tấn công. Sau đó sách tách phân quyền thành một bài toán riêng và trình bày kiến trúc tham chiếu.

Phần giữa so sánh mô hình tĩnh (ACL, RBAC) với mô hình động (ReBAC, ABAC, PBAC). Sách giải thích cấu trúc chính sách qua Cedar và mô hình PARC, rồi đối chiếu với XACML, OPA/Rego, OpenFGA và AWS IAM. Các chương sau thực hành viết chính sách Cedar cho tình huống ACME Corp. Tiếp theo là policy as code và kiểm thử chính sách, phân quyền cho microservice và API bên ngoài, và nguồn ngữ cảnh cho quyết định phân quyền (PIP, tín hiệu, cache, thu hồi).

## Đọc xong, bạn sẽ học được
- Phân biệt định danh, xác thực và phân quyền, và hiểu vai trò từng thành phần trong kiến trúc tham chiếu phân quyền.
- So sánh ACL, RBAC với ReBAC, ABAC, PBAC và biết khi nào nên chuyển từ phân quyền tĩnh sang phân quyền động.
- Biết cách mô hình hoá schema và viết chính sách Cedar có effect, scope, điều kiện, template và ràng buộc toàn cục cho một tình huống doanh nghiệp.
- Đánh giá Cedar so với XACML, OPA/Rego, OpenFGA và AWS IAM để chọn ngôn ngữ chính sách phù hợp.
- Biết cách quản lý và kiểm thử chính sách theo kiểu policy as code, rồi áp dụng cho microservice và API bên thứ ba.
- Nên biết trước: kiến thức cơ bản về hệ thống định danh, xác thực và kiến trúc phần mềm. Bản này chưa có phần SaaS và AI agent.
