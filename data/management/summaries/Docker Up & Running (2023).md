---
stem: Docker Up & Running (2023)
by: claude
model: non-claude
date: 2026-11-20 10:37
---

# Docker Up & Running (2023)

## Lĩnh vực
- Cloud & DevOps/Containers & Kubernetes

## Cấp độ
Trung cấp

## Tag
Docker, Dockerfile, Docker Compose, Docker Swarm, Amazon ECS, Prometheus, docker buildx, cgroups

## Sách nói về
Sách thực hành của O'Reilly về Docker, bản in thứ ba. Sách đi từ khái niệm cơ bản đến việc chạy container trong production. Phần đầu giải thích Docker giải quyết vấn đề gì và không làm được gì. Sách cũng trình bày kiến trúc client/server, chỉ ra container khác máy ảo ở đâu, rồi hướng dẫn cài đặt.

Phần giữa dạy viết Dockerfile, build và tối ưu image, kể cả build cho nhiều kiến trúc CPU. Sách cũng dạy quản lý vòng đời container, xem log, giám sát bằng Prometheus và debug tiến trình, mạng, filesystem. Sau đó sách dùng Docker Compose để dựng Rocket.Chat và bàn cách đưa container vào production. Kế đến là chạy container ở quy mô lớn với Swarm, Kubernetes và ECS/Fargate. Chương cuối nói về namespace, cgroup, bảo mật, cấu hình nâng cao và storage.

## Đọc xong, bạn sẽ học được
- Hiểu kiến trúc client/server của Docker và vì sao container nhẹ hơn nhưng cô lập kém hơn máy ảo.
- Biết cách viết Dockerfile, build, giảm kích thước image, đẩy image lên registry và build image cho nhiều kiến trúc.
- Biết cách tạo, tự khởi động lại, dừng, dọn container và debug tiến trình, mạng, filesystem bên trong container.
- Biết cách khai báo và chạy ứng dụng nhiều service bằng Docker Compose, đồng thời giám sát container bằng log và Prometheus.
- Phân biệt được các cách chạy container ở quy mô lớn: Docker Swarm, Kubernetes, Amazon ECS/Fargate.
- Nên biết trước: dùng thành thạo dòng lệnh Linux và có kiến thức mạng cơ bản.
