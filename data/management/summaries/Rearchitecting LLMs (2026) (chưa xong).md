---
stem: Rearchitecting LLMs (2026) (chưa xong)
by: claude
model: non-claude
date: 2026-11-14 00:37
---

# Rearchitecting LLMs (2026) (chưa xong)

## Lĩnh vực
- Large Language Models/LLM Foundations & Architecture/Small & Domain-Specific Models
- Large Language Models/LLM Foundations & Architecture/Transformers
- Large Language Models/LLM Foundations & Architecture/Pretraining & Fine-tuning
- Large Language Models/LLMOps & Serving

## Cấp độ
Chuyên sâu

## Tag
Pruning, Knowledge distillation, Quantization, QLoRA, KV cache, vLLM, Mixture of Experts, Hugging Face

## Sách nói về
Đây là bản đọc sớm (MEAP V07) của Manning. Sách chưa hoàn chỉnh và hiện có 9 chương. Chủ đề là "tái kiến trúc" một LLM có sẵn: sửa cấu trúc bên trong để được mô hình nhỏ hơn, nhanh hơn mà mất ít năng lực nhất. Chương 2 làm trọn một dự án mẫu theo các bước: đo baseline, cắt bớt layer, đánh giá bằng ARC và HellaSwag, rồi khôi phục năng lực bằng distillation.

Chương 3 so sánh Transformer hiện đại với DistilGPT2. Các chương sau đi sâu từng kỹ thuật. Đầu tiên là depth pruning, width pruning và knowledge distillation, gồm cả FDD và Skew KLD. Tiếp theo là quantization kèm QLoRA/QDoRA, và tối ưu attention bằng KV cache, vLLM. Cuối cùng là tự xây Mixture of Experts. Chương nào cũng có phần chuyển từ paper sang code và một hands-on lab.

## Đọc xong, bạn sẽ học được
- Hiểu cấu trúc Transformer hiện đại và quy trình tái kiến trúc gồm bốn bước: đo baseline, sửa cấu trúc, đánh giá, khôi phục năng lực.
- Biết cách làm depth pruning và width pruning, chọn block hoặc neuron theo cách tĩnh hay dựa trên dữ liệu, rồi đo ảnh hưởng lên cả benchmark lẫn tốc độ suy luận.
- Biết cách khôi phục năng lực cho mô hình đã cắt bằng knowledge distillation theo cặp teacher–student.
- Biết cách chuyên biệt hoá mô hình bằng QLoRA/QDoRA, và tăng tốc suy luận bằng KV cache, vLLM và việc gỡ bỏ các attention module dư thừa.
- Tự xây được một Mixture of Experts hai expert, huấn luyện router và dùng lại một mô hình đã fine-tune làm expert.
- Nên biết trước: Python, PyTorch, Hugging Face Transformers và kiến thức cơ bản về deep learning và LLM. Vì sách chưa hoàn chỉnh nên nội dung có thể còn thay đổi.
