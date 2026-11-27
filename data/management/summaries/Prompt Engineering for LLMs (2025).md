---
stem: Prompt Engineering for LLMs (2025)
by: claude
model: non-claude
date: 2026-11-14 00:35
---

# Prompt Engineering for LLMs (2025)

## Lĩnh vực
- Large Language Models/Prompt Engineering
- Large Language Models/LLM Application Development
- AI Agents/Agent Foundations

## Cấp độ
Trung cấp

## Tag
RAG, Few-shot prompting, Chain-of-thought, Tool calling, ReAct, Logprobs, RLHF, Tokenization

## Sách nói về
Sách thực hành của O'Reilly dành cho lập trình viên xây ứng dụng trên LLM, do hai kỹ sư từng làm GitHub Copilot viết. Phần I giải thích LLM như một cỗ máy hoàn thành tài liệu: tokenizer, sinh token tự hồi quy, ảo giác, bước chuyển sang mô hình chat qua RLHF, và vòng lặp biến bài toán của người dùng thành prompt rồi dịch kết quả ngược lại.

Phần II là các kỹ thuật lõi: chọn nội dung tĩnh (few-shot) và động (RAG, tóm tắt), sắp xếp các đoạn trong giới hạn ngữ cảnh, định hình đầu ra, dùng logprobs và chọn mô hình. Phần III mở rộng sang agent hội thoại có tool calling, workflow nhiều bước, đánh giá ứng dụng offline lẫn online, và các xu hướng sắp tới.

## Đọc xong, bạn sẽ học được
- Hiểu LLM xử lý văn bản theo token và sinh tự hồi quy ra sao, từ đó giải thích được ảo giác và những lỗi khi mô hình phải đếm hay soi từng ký tự.
- Biết cách thiết kế prompt thành một tài liệu mà mô hình dễ viết tiếp, kết hợp chỉ dẫn, ví dụ few-shot và ngữ cảnh lấy bằng RAG.
- Biết cách xếp ưu tiên và cắt gọt các đoạn ngữ cảnh cho vừa giới hạn token, đồng thời định hình đầu ra có điểm bắt đầu và kết thúc rõ ràng.
- Biết dùng logprobs để đo độ tin cậy của câu trả lời và dùng LLM làm bộ phân loại.
- Tự xây được agent hội thoại có tool calling và workflow nhiều bước, rồi đánh giá chúng bằng bộ ví dụ offline, cho LLM chấm điểm và A/B testing.
- Nên biết trước: lập trình cơ bản (ví dụ trong sách dùng Python) và đã từng gọi API của một mô hình ngôn ngữ như GPT.
