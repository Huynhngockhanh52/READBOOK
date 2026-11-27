---
stem: Cloud Security Handbook (2022)
by: claude
model: non-claude
date: 2026-11-14 00:00
---

# Cloud Security Handbook (2022)

## Lĩnh vực
- Application & Cloud Security/Cloud Security
- Application & Cloud Security/Cloud Security/AWS Security
- Application & Cloud Security/Cloud Security/Azure Security
- Cybersecurity Foundations/Governance, Risk & Compliance/Standards & Frameworks

## Cấp độ
Trung cấp

## Tag
AWS, Azure, Google Cloud, IAM, KMS, MITRE ATT&CK, Shared responsibility model, Multi-cloud

## Sách nói về
Đây là cẩm nang thực hành về bảo mật dịch vụ cloud. Mỗi vấn đề đều được trình bày lần lượt cho AWS, Azure và GCP. Phần 1 mở đầu bằng các mô hình triển khai, mô hình dịch vụ và shared responsibility model. Sau đó sách hướng dẫn bảo mật compute (VM, database được quản lý, container, serverless) và storage (object, block, file). Phần này cũng đi qua các dịch vụ mạng: virtual network, DNS, CDN, VPN, chống DDoS và WAF.

Phần 2 đi sâu vào IAM và MFA, giám sát và audit trail, phát hiện và ứng phó sự cố. Phần này cũng nói về mã hoá bằng KMS và quản lý secrets. Phần 3 xếp các mối đe doạ cloud thường gặp theo MITRE ATT&CK và giới thiệu các chuẩn tuân thủ ISO, SOC, CSA STAR, PCI DSS, GDPR, HIPAA. Phần này còn bàn cách làm việc với nhà cung cấp, kể cả pentest trên cloud. Phần 4 nói về hybrid cloud, multi-cloud và môi trường quy mô lớn.

## Đọc xong, bạn sẽ học được
- Hiểu shared responsibility model và biết phần bảo mật nào thuộc về bạn, phần nào thuộc về AWS, Azure hay GCP.
- Biết cách cấu hình an toàn VM, container, serverless, object/block storage và các dịch vụ mạng như WAF, VPN, chống DDoS trên cả ba nền tảng.
- Biết cách triển khai IAM, MFA, KMS, quản lý secrets và mã hoá dữ liệu khi truyền (in transit) và khi lưu (at rest).
- Biết cách bật audit trail, phát hiện mối đe doạ, ứng phó sự cố và thu thập chứng cứ số trong môi trường cloud.
- Phân tích được các mối đe doạ cloud thường gặp như misconfiguration, account hijacking, insecure API, insider threat, và nắm các yêu cầu tuân thủ chính (ISO, SOC, PCI DSS, GDPR, HIPAA).
- Nên biết trước: kiến thức cơ bản về mạng và hệ điều hành, và đã dùng qua console hoặc CLI của ít nhất một nhà cung cấp cloud.
