---
stem: Build an AI Agent from Scratch (2026)
by: claude
model: non-claude
date: 2026-11-14 00:08
---

# Build an AI Agent from Scratch (2026)

## Lĩnh vực
- AI Agents/Agent Foundations
- AI Agents/Agent Platforms & Infrastructure/Agent Memory & Skills
- AI Agents/Multi-Agent Systems
- Large Language Models/Retrieval-Augmented Generation

## Cấp độ
Trung cấp

## Tag
Python, OpenAI API, ReAct, Function calling, Embeddings, E2B, Code execution sandbox, Reflection

## Sách nói về
Đây là sách thực hành của Manning, hướng dẫn tự viết một AI agent bằng Python từ đầu. Agent gọi LLM qua OpenAI API và không dùng framework có sẵn. Phần 1 giải thích agent là gì và vì sao LLM đóng vai trò "bộ não". Tiếp theo là cách cho agent gọi tool, rồi ghép các phần lại thành một ReAct agent cơ bản.

Phần 2 lần lượt nâng cấp agent đó. Agent được thêm kho tri thức bằng RAG, bộ nhớ, khả năng lập kế hoạch và reflection để làm các việc phức tạp. Sau đó agent được cho chạy code trong sandbox E2B, làm việc với file qua workspace và CLI, và dùng cơ chế agent skills để nạp thông tin về tool dần dần. Hai chương cuối nói về điều phối nhiều agent và cách đánh giá agent.

## Đọc xong, bạn sẽ học được
- Hiểu cấu trúc của một AI agent và vòng lặp ReAct (suy luận, hành động, quan sát), đồng thời tự viết được vòng lặp này bằng Python.
- Biết cách định nghĩa tool cho LLM gọi qua function calling và gắn RAG để agent tra cứu kho tri thức.
- Biết cách thêm bộ nhớ, lập kế hoạch và reflection để agent làm được các việc nhiều bước.
- Biết cách cho agent chạy code an toàn trong sandbox E2B, thao tác file qua workspace và CLI, và tổ chức tool thành agent skills theo kiểu chỉ nạp khi cần.
- Biết cách cho nhiều agent phối hợp với nhau và cách đánh giá chất lượng agent.
- Nên biết trước: lập trình Python cơ bản, cách gọi API, và cần có OpenAI API key (xem phụ lục).
