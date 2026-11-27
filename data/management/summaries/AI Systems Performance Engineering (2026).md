---
stem: AI Systems Performance Engineering (2026)
by: claude
model: non-claude
date: 2026-11-13 20:45
---

# AI Systems Performance Engineering (2026)

## Lĩnh vực
- Large Language Models/LLMOps & Serving
- Hardware & Embedded Systems/Computer Architecture
- Computer Networking/Data Center & Cloud Networking
- Cloud & DevOps/Containers & Kubernetes

## Cấp độ
Chuyên sâu

## Tag
CUDA, NVLink, NCCL, RDMA, GPUDirect Storage, Nsight Compute, Roofline model, PyTorch

## Sách nói về
Đây là cẩm nang chuyên sâu của O'Reilly về tối ưu hiệu năng "full-stack" cho hệ thống AI huấn luyện và suy luận quy mô lớn. Sách lấy tinh thần đồng thiết kế phần cứng và phần mềm (mechanical sympathy) và đo hiệu quả bằng "goodput". Phần đầu nói về phần cứng: superchip CPU-GPU, rack nhiều GPU, NVLink, điện năng và làm mát. Tiếp theo là tinh chỉnh OS, driver, Docker, Kubernetes, giao tiếp phân tán (RDMA, NCCL, NIXL) và I/O lưu trữ (NVMe, GDS, checkpoint).

Phần lõi đi vào kiến trúc GPU và CUDA: roofline, mẫu truy cập bộ nhớ, shared memory, occupancy, warp divergence, ILP, tiling và kernel fusion. Mục lục được cung cấp dừng ở chương 9. Theo thông tin chung về sách, các chương sau nói tiếp về PyTorch, trình biên dịch và tối ưu suy luận phân tán.

## Đọc xong, bạn sẽ học được
- Hiểu GPU, CPU, NVLink, mạng, lưu trữ và phần mềm tác động lẫn nhau thế nào tới throughput và goodput của hệ thống AI.
- Biết cách tinh chỉnh OS, NUMA, driver GPU, container runtime và Kubernetes theo topology cho môi trường GPU.
- Biết cách cho giao tiếp chạy chồng lên tính toán, và tối ưu NCCL, RDMA, GPUDirect Storage cho huấn luyện và suy luận nhiều GPU.
- Phân tích kernel CUDA bằng roofline model và Nsight Compute để biết nó bị giới hạn bởi tính toán (compute-bound) hay bộ nhớ (memory-bound), và đọc được nguyên nhân warp stall.
- Tự tối ưu kernel CUDA bằng coalescing, vectorized access, tiling với shared memory, tránh bank conflict, warp shuffle, tăng occupancy và kernel fusion.
- Nên biết trước: nền tảng mạng nơ-ron, Python và ML cơ bản; nên có thêm C++/CUDA cơ bản và Linux để theo được phần kernel và tinh chỉnh hệ thống.
