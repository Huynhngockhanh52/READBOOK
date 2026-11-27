---
stem: LLMs in Production (2025)
by: claude
model: non-claude
date: 2026-11-14 00:28
---

# LLMs in Production (2025)

## Lĩnh vực
- Large Language Models/LLMOps & Serving
- Large Language Models/LLM Foundations & Architecture/Pretraining & Fine-tuning
- Large Language Models/LLM Application Development
- Large Language Models/Prompt Engineering

## Cấp độ
Trung cấp

## Tag
Python, PyTorch, Hugging Face, Quantization, LoRA, Llama 3, Vector database, Raspberry Pi

## Sách nói về
Đây là sách thực hành, hướng dẫn trọn quy trình đưa LLM vào production, từ lý thuyết đến dự án cụ thể. Phần đầu bàn về việc nên tự xây hay mua dịch vụ LLM, rồi đi từ các kỹ thuật mô hình hoá ngôn ngữ đến attention và transformer. Tiếp theo là LLMOps: các khó khăn khi vận hành (độ trễ, GPU, giới hạn token, ảo giác, chi phí), các kỹ thuật nén mô hình, tính toán phân tán và hạ tầng gồm model registry, vector database, giám sát.

Các chương giữa lần lượt nói về chọn và đánh giá mô hình, chuẩn bị dữ liệu, huấn luyện trên nhiều GPU, dựng LLM service và triển khai lên edge, prompt engineering, xây ứng dụng và agent. Phần cuối có ba dự án: viết lại Llama 3 rồi đưa lên Hugging Face Space, làm copilot lập trình dưới dạng extension VS Code, và chạy LLM trên Raspberry Pi.

## Đọc xong, bạn sẽ học được
- Biết cách cân nhắc giữa tự triển khai và mua dịch vụ LLM dựa trên chi phí, độ trễ và yêu cầu GPU.
- Hiểu cơ chế attention, kiến trúc transformer và các kỹ thuật nén như quantization, pruning, distillation.
- Biết cách đánh giá LLM bằng metric, benchmark và bộ đánh giá tự xây, cũng như làm sạch và chuẩn bị dữ liệu huấn luyện.
- Biết cách huấn luyện hoặc fine-tune (kể cả bằng LoRA) trên nhiều GPU, rồi dựng LLM service có autoscaling, batching và giám sát.
- Tự xây được ứng dụng LLM hoàn chỉnh như copilot lập trình trong VS Code, hoặc chạy mô hình đã lượng tử hoá trên Raspberry Pi.
- Nên biết trước: Python, machine learning cơ bản; biết thêm DevOps hoặc Kubernetes sẽ đọc phần hạ tầng dễ hơn.
