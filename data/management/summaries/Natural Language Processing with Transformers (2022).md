---
stem: Natural Language Processing with Transformers (2022)
by: claude
model: non-claude
date: 2026-11-14 00:25
---

# Natural Language Processing with Transformers (2022)

## Lĩnh vực
- Large Language Models/LLM Foundations & Architecture/Transformers
- Machine Learning & Deep Learning/Natural Language Processing
- Large Language Models/LLM Foundations & Architecture/Pretraining & Fine-tuning

## Cấp độ
Trung cấp

## Tag
Hugging Face, PyTorch, BERT, GPT-2, XLM-RoBERTa, Knowledge distillation, Quantization, ONNX Runtime

## Sách nói về
Đây là sách thực hành của O'Reilly do các kỹ sư Hugging Face viết. Sách dạy cách dùng mô hình Transformer cho các bài toán NLP qua thư viện Hugging Face Transformers. Phần mở đầu trình bày khung encoder-decoder, cơ chế attention, transfer learning và hệ sinh thái Hugging Face. Tiếp theo, sách mổ xẻ kiến trúc encoder và decoder của Transformer.

Các chương giữa đi qua từng bài toán cụ thể: phân loại văn bản, NER đa ngôn ngữ, sinh văn bản với các chiến lược decoding, tóm tắt và hỏi đáp trên đánh giá sản phẩm. Phần cuối nói về cách làm mô hình gọn và nhanh hơn khi đưa vào production, cách xử lý khi thiếu dữ liệu gán nhãn và cách huấn luyện mô hình từ đầu. Chương kết bàn về hướng phát triển như scaling và Transformer đa phương thức.

## Đọc xong, bạn sẽ học được
- Hiểu cơ chế self-attention, cấu trúc encoder và decoder, và khác biệt giữa các họ mô hình như BERT, GPT, T5.
- Biết cách fine-tune mô hình pretrained bằng Hugging Face Transformers cho phân loại văn bản, NER đa ngôn ngữ, tóm tắt và hỏi đáp; biết chọn chiến lược decoding (beam search, top-k, nucleus sampling) và đo chất lượng bằng BLEU, ROUGE.
- Biết làm mô hình nhỏ hơn và chạy nhanh hơn khi triển khai bằng knowledge distillation, quantization, ONNX Runtime và weight pruning.
- Biết xây bộ phân loại khi có ít hoặc không có nhãn bằng zero-shot, data augmentation và cách tận dụng dữ liệu chưa gán nhãn.
- Tự xây được tokenizer và tự huấn luyện từ đầu một mô hình sinh code Python trên tập dữ liệu lớn.
- Nên biết trước: lập trình Python, kiến thức deep learning cơ bản và đã quen PyTorch hoặc TensorFlow.
