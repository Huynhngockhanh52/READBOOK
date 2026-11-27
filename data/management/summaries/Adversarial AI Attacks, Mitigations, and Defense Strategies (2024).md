---
stem: Adversarial AI Attacks, Mitigations, and Defense Strategies (2024)
by: claude
model: non-claude
date: 2026-11-13 23:59
---

# Adversarial AI Attacks, Mitigations, and Defense Strategies (2024)

## Lĩnh vực
- AI Security/Security of AI Systems/Adversarial Machine Learning
- AI Security/Security of AI Systems/Privacy-Preserving ML
- AI Security/Security of AI Systems/LLM Security & Privacy

## Cấp độ
Trung cấp

## Tag
Data poisoning, Backdoor, Evasion attack, Model extraction, Membership inference, Differential privacy, Deepfake, Prompt injection

## Sách nói về
Đây là sách thực hành về các tấn công đối kháng nhắm vào hệ thống AI và cách phòng thủ. Phần đầu ôn nhanh ML và deep learning. Sau đó sách dựng một "adversarial playground" bằng Python và Jupyter, trong đó mục tiêu là một dịch vụ nhận dạng ảnh dùng CNN, rồi đặt các biện pháp bảo mật nền tảng cho môi trường này.

Phần 2 trình bày tấn công trong lúc phát triển mô hình: poisoning, backdoor, clean-label, cài Trojan qua pickle và Keras layer, rủi ro chuỗi cung ứng và AI/ML SBOM. Phần 3 nói về mô hình đã triển khai: evasion trên ảnh và văn bản (TextAttack), đánh cắp mô hình, model inversion, membership inference. Phần này cũng giới thiệu differential privacy, federated learning và mã hoá. Phần 4 chuyển sang GAN và deepfake. Theo mục lục đầy đủ của sách, các chương sau bàn về tấn công LLM bằng prompt, poisoning LLM và MLSecOps.

## Đọc xong, bạn sẽ học được
- Hiểu các điểm trong vòng đời ML mà kẻ tấn công có thể chen vào, từ dữ liệu huấn luyện đến mô hình đang chạy.
- Biết cách thực hiện và phòng chống các tấn công poisoning, backdoor và cài Trojan vào mô hình qua pickle hoặc Keras Lambda/custom layer.
- Tự dựng được tấn công evasion trên ảnh và văn bản, gồm cả UAP và tấn công black-box dựa vào transferability.
- Phân tích được rủi ro đánh cắp mô hình và rò rỉ dữ liệu (model extraction, model inversion, membership inference), rồi giảm thiểu bằng differential privacy và federated learning.
- Hiểu cách GAN bị lợi dụng để tạo deepfake và tấn công đối kháng, cùng các rủi ro mới mà AI tạo sinh và LLM mang lại.
- Nên biết trước: lập trình Python và kiến thức machine learning cơ bản; quen TensorFlow/Keras sẽ giúp làm theo các bài thực hành dễ hơn.
