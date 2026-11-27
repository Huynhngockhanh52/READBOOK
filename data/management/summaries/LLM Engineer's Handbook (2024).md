---
stem: LLM Engineer's Handbook (2024)
by: claude
model: non-claude
date: 2026-11-14 00:26
---

# LLM Engineer's Handbook (2024)

## Lĩnh vực
- Large Language Models/LLMOps & Serving
- Large Language Models/LLM Foundations & Architecture/Pretraining & Fine-tuning
- Large Language Models/Retrieval-Augmented Generation
- Machine Learning & Deep Learning/MLOps

## Cấp độ
Trung cấp

## Tag
Python, ZenML, Qdrant, MongoDB, AWS SageMaker, DPO, Llama 3.1, Quantization

## Sách nói về
Đây là cẩm nang thực hành về kỹ thuật LLM, đi từ đầu đến cuối quy trình. Cả cuốn xoay quanh một dự án: xây "LLM Twin", một mô hình viết theo phong cách của một người cụ thể. Sách mở đầu bằng kiến trúc chia hệ thống thành ba pipeline feature, training và inference (FTI). Tiếp theo là phần cài đặt công cụ MLOps/LLMOps, cơ sở dữ liệu vector và AWS. Sau đó sách xây pipeline thu thập dữ liệu và feature pipeline cho RAG.

Phần giữa nói về supervised fine-tuning (SFT) trên instruction dataset tự tạo, căn chỉnh theo sở thích người dùng bằng DPO, rồi cách đánh giá mô hình và hệ RAG. Các chương cuối bàn về tối ưu suy luận (model parallelism, quantization) và RAG inference pipeline. Sách kết thúc bằng việc triển khai dịch vụ có autoscaling và đưa LLMOps lên cloud.

## Đọc xong, bạn sẽ học được
- Biết cách dùng kiến trúc FTI để thiết kế một hệ thống LLM hoàn chỉnh, từ thu thập dữ liệu đến phục vụ mô hình.
- Tự xây được pipeline thu thập dữ liệu và feature pipeline RAG: làm sạch, chia chunk, tạo embedding và lưu vào vector database.
- Biết cách tạo instruction dataset và preference dataset, rồi fine-tune mô hình Llama bằng SFT (LoRA/QLoRA) và DPO.
- Biết cách đánh giá mô hình và hệ RAG, và tăng tốc suy luận bằng quantization và model parallelism.
- Biết cách triển khai inference pipeline lên AWS SageMaker có autoscaling, kèm các thực hành LLMOps như CI/CD và giám sát prompt.
- Nên biết trước: lập trình Python và kiến thức machine learning cơ bản; đã quen với cloud/AWS thì càng dễ theo.
