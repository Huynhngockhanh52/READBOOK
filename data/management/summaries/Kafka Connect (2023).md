---
stem: Kafka Connect (2023)
by: claude
model: non-claude
date: 2026-11-20 10:39
---

# Kafka Connect (2023)

## Lĩnh vực
- Data Science & Engineering/Data Engineering
- Data Science & Engineering/Big Data & Distributed Processing
- Cloud & DevOps/Containers & Kubernetes

## Cấp độ
Trung cấp

## Tag
Apache Kafka, Kafka Connect, CDC, Debezium, MirrorMaker, SMT, Strimzi, Java

## Sách nói về
Đây là cẩm nang thực hành về Kafka Connect, framework tích hợp dữ liệu đi kèm Apache Kafka. Sách viết cho kỹ sư dữ liệu, lập trình viên và người vận hành hệ thống. Phần đầu giới thiệu các tính năng của Kafka Connect như kiến trúc plug-in, khả năng mở rộng và định nghĩa pipeline bằng khai báo. Phần này cũng nêu các use case như CDC, mirror cluster, xây data lake, gom log và hiện đại hoá hệ thống cũ, rồi ôn lại nền tảng Kafka.

Phần hai phân tích các thành phần của một pipeline, cách thiết kế pipeline hiệu quả, chạy thử các connector cụ thể và mirror cluster bằng MirrorMaker. Phần ba nói về vận hành production: triển khai, cấu hình, giám sát và quản trị trên Kubernetes. Phần cuối hướng dẫn tự viết source/sink connector và các plug-in mở rộng cho connector và worker.

## Đọc xong, bạn sẽ học được
- Hiểu kiến trúc Kafka Connect gồm worker, connector, task, converter và transformation, và cách chúng phối hợp trong một pipeline.
- Biết cách thiết kế pipeline đưa dữ liệu vào và ra khỏi Kafka: chọn connector, định dạng dữ liệu, đảm bảo thứ tự và xử lý lỗi.
- Biết cách sao chép dữ liệu và đồng bộ giữa các cluster Kafka bằng MirrorMaker.
- Biết cách triển khai, cấu hình, giám sát cụm Kafka Connect trong production và quản trị chúng trên Kubernetes.
- Tự viết được source/sink connector và plug-in mở rộng bằng Java.
- Nên biết trước: lập trình Java (nhất là cho Phần IV), kiến thức Linux và hệ phân tán cơ bản; nếu đã từng dùng Kafka thì đọc nhanh hơn.
