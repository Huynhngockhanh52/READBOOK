---
stem: Cloud Native Data Center Networking (2020)
by: claude
model: non-claude
date: 2026-11-13 20:45
---

# Cloud Native Data Center Networking (2020)

## Lĩnh vực
- Computer Networking/Data Center & Cloud Networking
- Computer Networking/SDN & Network Virtualization
- Computer Networking/Networking Fundamentals
- Computer Networking/Network Automation & Programmability

## Cấp độ
Trung cấp

## Tag
Clos, Leaf-spine, BGP, OSPF, VXLAN, EVPN, Network disaggregation, Kubernetes networking

## Sách nói về
Sách chuyên khảo của O'Reilly, do Dinesh G. Dutt viết, về kiến trúc, giao thức và công cụ cho mạng trung tâm dữ liệu hiện đại. Phần đầu giải thích vì sao thiết kế access-aggregation-core dựa trên bridging khó mở rộng, phức tạp và khó đoán trước khi gặp các ứng dụng mới. Sau đó sách trình bày topology Clos: oversubscription, cách mở rộng, failure domain nhỏ và các mô hình gắn host.

Các chương tiếp theo bàn về network disaggregation và ONIE, các mô hình NOS, cách chọn giao thức định tuyến kèm BFD, ảo hoá mạng bằng tunnel và VXLAN. Sách cũng đi qua mạng container và Kubernetes, multicast với PIM-SM, kết nối biên và hybrid cloud, rồi chuyển sang tự động hoá mạng. Mục lục được cung cấp chỉ đến chương 10. Bản đầy đủ của sách còn các chương về quan sát mạng và triển khai OSPF, BGP, EVPN.

## Đọc xong, bạn sẽ học được
- Hiểu vì sao topology Clos (leaf-spine) dùng routing làm nền kết nối và thay được mô hình access-aggregation-core, kể cả cách tính oversubscription và mở rộng quy mô.
- Biết cách đánh giá network disaggregation, ONIE và các kiểu thiết kế NOS khi chọn phần cứng và phần mềm cho trung tâm dữ liệu.
- So sánh được giao thức distance vector với link-state, từ đó chọn OSPF hay BGP cho mạng Clos và dùng BFD để phát hiện lỗi nhanh.
- Hiểu cách ảo hoá mạng bằng overlay VXLAN, gồm cả bridging lẫn routing, và vai trò của control protocol như EVPN.
- Phân tích được cách container kết nối mạng qua namespace và veth, và so sánh các giải pháp mạng cho Kubernetes.
- Nên biết trước: kiến thức mạng cơ bản (Ethernet, IP, định tuyến) và làm quen với Linux.
