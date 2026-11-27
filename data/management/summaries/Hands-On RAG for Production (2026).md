---
stem: Hands-On RAG for Production (2026)
by: claude
model: non-claude
date: 2026-11-14 00:25
---

# Hands-On RAG for Production (2026)

## Lĩnh vực
- Large Language Models/Retrieval-Augmented Generation
- Large Language Models/LLMOps & Serving
- Large Language Models/LLM Foundations & Architecture/LLM Evaluation

## Cấp độ
Trung cấp

## Tag
LangChain, Embedding, Chunking, Vector search, Vectara, LLM-as-a-Judge, Knowledge Graph, Agentic RAG

## Sách nói về
Sách thực hành về cách xây dựng và vận hành hệ thống RAG trong môi trường production. Phần đầu giải thích cách RAG hoạt động qua hai luồng ingestion và query, có ví dụ với LangChain và so sánh RAG với fine-tuning. Sau đó sách đi qua từng thành phần của RAG stack: parsing tài liệu, chunking, embedding model, vector database và LLM sinh câu trả lời.

Các chương giữa nói về mở rộng quy mô (ingestion và retrieval nâng cao, guardrail, kiểm soát hallucination), kiến trúc tham chiếu để đưa từ PoC lên production, nên tự xây hay dùng nền tảng như Vectara, và cách đánh giá hệ thống. Phần cuối mở rộng sang AI agent, RAG đa phương thức, knowledge graph và hướng phát triển của RAG.

## Đọc xong, bạn sẽ học được
- Hiểu kiến trúc RAG stack với hai luồng ingestion và query, và biết khi nào nên chọn RAG thay vì fine-tuning.
- Biết cách chọn và kết hợp các thành phần: công cụ parsing, cách chunking, embedding model, vector database và LLM.
- Biết cách dùng retrieval nâng cao, guardrail và các kỹ thuật giảm hallucination khi mở rộng hệ thống.
- Biết cách thiết kế kiến trúc production, đánh giá chất lượng bằng LLM-as-a-Judge, metric và phản hồi người dùng, đồng thời theo dõi latency và uptime.
- Biết cách mở rộng RAG cho tài liệu có bảng, ảnh, audio, video, kết hợp knowledge graph và chuyển sang agentic RAG.
- Nên biết trước: lập trình Python và hiểu biết cơ bản về LLM, embedding.
