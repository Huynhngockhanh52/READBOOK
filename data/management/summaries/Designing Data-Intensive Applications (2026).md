---
stem: Designing Data-Intensive Applications (2026)
by: claude
model: non-claude
date: 2026-11-13 23:14
---

# Designing Data-Intensive Applications (2026)

## Lĩnh vực
- Software Engineering/Software Architecture & Design
- Data Science & Engineering/Big Data & Distributed Processing
- Data Science & Engineering/Databases
- Data Science & Engineering/Data Engineering

## Cấp độ
Trung cấp

## Tag
Distributed systems, Replication, Sharding, Transactions, Consensus, Stream processing, Event sourcing, OLAP

## Sách nói về
Đây là bản thứ hai (2026) của một cuốn sách kinh điển về thiết kế hệ thống dữ liệu. Sách tập trung vào nguyên lý và các đánh đổi, không hướng dẫn riêng một công cụ nào. Phần đầu bàn về lựa chọn kiến trúc: hệ vận hành hay hệ phân tích, cloud hay tự host, phân tán hay một node. Tiếp theo là yêu cầu phi chức năng, các mô hình dữ liệu (quan hệ, document, graph, event sourcing/CQRS, DataFrame), cách lưu trữ và đánh chỉ mục, rồi đến mã hoá dữ liệu và cách tiến hoá schema.

Phần giữa đi sâu vào hệ phân tán: replication, sharding, transaction, lỗi mạng và đồng hồ, linearizability và consensus. Phần cuối nói về batch, stream processing, ý tưởng "unbundling databases", và trách nhiệm đạo đức với quyền riêng tư.

## Đọc xong, bạn sẽ học được
- Biết cách đặt yêu cầu phi chức năng: đo độ trễ theo percentile, độ tin cậy, khả năng mở rộng và khả năng bảo trì.
- Hiểu cách hoạt động của LSM-tree, B-tree và lưu trữ dạng cột để chọn cơ sở dữ liệu hợp với tải OLTP hoặc tải phân tích.
- Biết cách chọn mô hình replication (single-leader, multi-leader, leaderless) và chiến lược sharding, xử lý được độ trễ sao chép và xung đột ghi.
- Phân biệt được các mức cô lập của transaction, nhận ra các lỗi như lost update, write skew, và biết các cách đạt serializability.
- Hiểu giới hạn của hệ phân tán, vai trò của consensus, và cách dùng event log, stream processing để đồng bộ dữ liệu dẫn xuất.
- Nên biết trước: có kinh nghiệm lập trình backend và đã làm việc với cơ sở dữ liệu (SQL, mô hình client–server).
