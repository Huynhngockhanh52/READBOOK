---
stem: Learning LangChain (2025)
by: claude
model: non-claude
date: 2026-11-14 00:32
---

# Learning LangChain (2025)

## Lĩnh vực
- Large Language Models/LLM Application Development
- Large Language Models/Retrieval-Augmented Generation
- AI Agents/Agent Foundations
- Large Language Models/LLMOps & Serving

## Cấp độ
Trung cấp

## Tag
LangChain, LangGraph, LangSmith, PGVector, Embeddings, Structured output, Python, JavaScript

## Sách nói về
Sách thực hành của O'Reilly về cách xây ứng dụng LLM bằng LangChain và LangGraph, có code mẫu bằng cả Python và JavaScript. Sách mở đầu bằng phần cơ bản: gọi model, dùng prompt template, lấy đầu ra JSON và ghép các thành phần qua Runnable interface. Hai chương RAG đi từ lập chỉ mục (embedding, chia chunk, lưu vào PGVector, theo dõi thay đổi tài liệu) đến truy xuất bằng query transformation, routing và query construction.

Phần sau dùng LangGraph để thêm bộ nhớ cho chatbot, so sánh các cognitive architecture rồi đi vào agent: vòng plan-do, xử lý khi có nhiều tool, reflection, subgraph và multi-agent. Các chương cuối nói về structured output, triển khai lên LangGraph Platform, kiểm thử và giám sát ứng dụng, rồi giới thiệu các mẫu sản phẩm LLM.

## Đọc xong, bạn sẽ học được
- Biết cách dùng LangChain để gọi LLM, tái sử dụng prompt, lấy đầu ra có cấu trúc và ghép chuỗi xử lý bằng Runnable interface.
- Tự xây được một pipeline RAG: chia chunk, tạo embedding, lưu vào PGVector và cải thiện truy xuất bằng query transformation và routing.
- Biết cách dùng StateGraph của LangGraph để thêm bộ nhớ hội thoại và dựng agent có gọi tool, reflection, subgraph và multi-agent.
- Phân biệt được các kiến trúc LLM call, chain, router và agent để chọn mức tự chủ phù hợp cho ứng dụng.
- Biết cách triển khai ứng dụng lên LangGraph Platform và đánh giá, giám sát nó qua từng giai đoạn phát triển.
- Nên biết trước: lập trình Python hoặc JavaScript cơ bản; đã từng gọi API của LLM sẽ dễ theo hơn.
