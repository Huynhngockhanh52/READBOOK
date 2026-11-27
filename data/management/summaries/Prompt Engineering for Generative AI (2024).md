---
stem: Prompt Engineering for Generative AI (2024)
by: claude
model: non-claude
date: 2026-11-14 00:33
---

# Prompt Engineering for Generative AI (2024)

## Lĩnh vực
- Large Language Models/Prompt Engineering
- Large Language Models/LLM Application Development
- Machine Learning & Deep Learning/Generative Models
- Large Language Models/Retrieval-Augmented Generation

## Cấp độ
Trung cấp

## Tag
ChatGPT, OpenAI API, LangChain, Python, Few-shot prompting, Function calling, Tiktoken, Stable Diffusion

## Sách nói về
Đây là sách thực hành của O'Reilly về prompt engineering cho mô hình sinh văn bản và sinh ảnh. Sách mở đầu bằng năm nguyên tắc viết prompt: đưa định hướng, chỉ rõ định dạng, cho ví dụ, đánh giá chất lượng và chia nhỏ công việc. Phần tiếp theo giới thiệu nền tảng LLM: kiến trúc Transformer, so sánh GPT-4, Gemini, Llama, Mistral và Claude, cùng quantization và LoRA.

Chương 3 trình bày các kỹ thuật thường dùng với ChatGPT: sinh JSON/YAML, tóm tắt, chunking bằng SpaCy và Tiktoken, role prompting, phân loại và meta prompting. Chương 4 chuyển sang LangChain với LCEL, output parser, function calling, few-shot template, text splitter và prompt chaining. Mục lục được trích chỉ đến chương 4. Bản đầy đủ còn có các chương về vector database, autonomous agent, sinh ảnh với Midjourney và Stable Diffusion, và xây dựng ứng dụng AI hoàn chỉnh.

## Đọc xong, bạn sẽ học được
- Áp dụng năm nguyên tắc prompting để viết, kiểm tra và cải thiện prompt có hệ thống.
- Biết cách buộc LLM trả về JSON/YAML đúng cấu trúc, xử lý payload lỗi và trích xuất dữ liệu bằng function calling.
- Biết cách chia văn bản dài theo token (Tiktoken, SpaCy, sliding window) để tóm tắt trong giới hạn context window và ước tính chi phí gọi API.
- Tự xây chuỗi prompt trong LangChain bằng prompt template, LCEL, output parser và few-shot example.
- Đánh giá đầu ra của LLM bằng criteria evaluation, majority vote và LangChain evals.
- Nên biết trước: Python cơ bản và cách gọi API của OpenAI.
