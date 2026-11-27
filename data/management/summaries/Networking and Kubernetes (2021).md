---
stem: Networking and Kubernetes (2021)
by: claude
model: non-claude
date: 2026-11-14 00:17
---

# Networking and Kubernetes (2021)

## Lĩnh vực
- Cloud & DevOps/Containers & Kubernetes
- Computer Networking/Data Center & Cloud Networking
- Operating Systems & Administration/Linux & Shell

## Cấp độ
Trung cấp

## Tag
CNI, kube-proxy, iptables, Docker, NetworkPolicy, Ingress, Service Mesh, EKS

## Sách nói về
Sách giải thích mạng Kubernetes đi từ tầng thấp lên tầng cao, viết cho người quản trị cluster muốn biết điều gì đang diễn ra bên dưới các lớp trừu tượng của Kubernetes. Sách mở đầu bằng lịch sử mạng, mô hình OSI và TCP/IP. Phần tiếp theo nói về mạng trên Linux: network interface, bridge, cách kernel xử lý gói tin bằng netfilter/iptables, định tuyến và các công cụ dò lỗi mạng.

Sau đó sách chuyển sang mạng container (namespace, cgroups, cách các container kết nối với nhau), rồi đến mô hình mạng của Kubernetes: kubelet, chuẩn CNI và các plugin CNI, kube-proxy, NetworkPolicy, DNS, IPv4/IPv6 dual stack. Các chương cuối nói về Service, Endpoints/EndpointSlice, Ingress, service mesh, và cách Kubernetes kết nối mạng trên AWS, GCP và Azure.

## Đọc xong, bạn sẽ học được
- Lần theo được đường đi của gói tin, từ network interface và bridge trên Linux, qua netfilter/iptables, đến pod và Service trong cluster.
- Biết dùng các công cụ như ping, traceroute, dig, netstat, curl để tìm lỗi mạng trên node và trong container.
- Hiểu cách plugin CNI cấp địa chỉ và kết nối mạng cho pod, và cách kube-proxy hiện thực Service.
- Biết viết NetworkPolicy, cấu hình Ingress và Ingress controller, và cân nhắc được khi nào nên dùng service mesh.
- Phân biệt được cách mạng Kubernetes chạy trên các dịch vụ Kubernetes của AWS, GCP và Azure.
- Nên biết trước: Linux cơ bản, khái niệm container và các đối tượng Kubernetes thường gặp như Pod, Deployment.
