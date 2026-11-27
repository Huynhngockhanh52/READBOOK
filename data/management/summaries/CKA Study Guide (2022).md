---
stem: CKA Study Guide (2022)
by: claude
model: non-claude
date: 2026-11-13 20:44
---

# CKA Study Guide (2022)

## Lĩnh vực
- Cloud & DevOps/Containers & Kubernetes

## Cấp độ
Trung cấp

## Tag
CKA, kubectl, kubeadm, etcd, RBAC, Ingress, CoreDNS, Helm

## Sách nói về
Đây là sách luyện thi chứng chỉ Certified Kubernetes Administrator (CKA) của O'Reilly, xếp chương theo các mảng của đề thi. Chương đầu giới thiệu mục tiêu đề thi và môi trường làm bài, hướng dẫn quản lý thời gian và đưa ra mẹo dùng kubectl cho nhanh.

Các chương sau lần lượt đi qua từng mảng. Mảng đầu là RBAC, dựng cluster và sao lưu, khôi phục etcd. Tiếp theo là Deployment, rolling update, scale và dữ liệu cấu hình. Sau đó là giới hạn tài nguyên khi lập lịch Pod và các công cụ templating. Phần mạng gồm Service, Ingress, CoreDNS và chọn plugin CNI. Phần lưu trữ gồm Volume, PersistentVolume và StorageClass. Cuối sách là log, giám sát và xử lý sự cố. Mỗi chương kết thúc bằng phần điểm cần nắm cho kỳ thi và bài tập mẫu.

## Đọc xong, bạn sẽ học được
- Hiểu cấu trúc đề thi CKA và biết thao tác kubectl nhanh (đặt context và namespace, dùng alias, auto-completion) để làm kịp bài thi thực hành.
- Biết dựng cluster bằng kubeadm, phân quyền bằng RBAC, sao lưu và khôi phục etcd.
- Biết triển khai, rolling update, rollback và scale ứng dụng bằng Deployment; biết đặt giới hạn tài nguyên và đưa cấu hình vào Pod qua ConfigMap, Secret.
- Biết đưa ứng dụng ra ngoài bằng Service, Ingress và cấu hình CoreDNS; biết cấp lưu trữ bền vững cho Pod bằng PersistentVolume, PersistentVolumeClaim, StorageClass.
- Biết dùng log và số liệu giám sát để tìm nguyên nhân khi ứng dụng hoặc thành phần cluster gặp lỗi.
- Nên biết trước: dùng thành thạo dòng lệnh Linux, hiểu container, biết các khái niệm Kubernetes cơ bản như Pod, Namespace và cách viết manifest YAML.
