---
stem: RAG with Python Cookbook (2026)
by: claude
model: non-claude
date: 2026-11-14 00:35
---

# RAG with Python Cookbook (2026)

## Lĩnh vực
- Large Language Models/Retrieval-Augmented Generation
- Data Science & Engineering/Databases
- AI Agents/Agent Protocols & Tools

## Cấp độ
Trung cấp

## Tag
Python, Embeddings, pgvector, Chroma, FAISS, Neo4j, LangGraph, MCP

## Sách nói về
Đây là sách dạng cookbook, gồm các recipe thực hành bằng Python để xây hệ thống RAG từ đầu đến cuối. Sách mở đầu bằng việc chọn use case, chuẩn bị môi trường (VS Code, Jupyter, file .env) và dựng ứng dụng RAG đầu tiên. Sau đó sách hướng dẫn gọi foundation model qua API của OpenAI, Gemini và Anthropic, hoặc chạy model cục bộ với Ollama.

Các chương giữa đi lần lượt theo pipeline. Đầu tiên là nạp dữ liệu từ Word, PDF, Excel, PostgreSQL, âm thanh, ảnh và video, dùng OCR và mô hình đa phương thức. Tiếp theo là chunking, embedding, rồi lưu trữ trên FAISS, Chroma hoặc pgvector. Sau cùng là các kỹ thuật retrieval như HyDE, multiquery và reranking. Ba chương cuối bàn về agentic RAG, Graph RAG với Neo4j và cách đánh giá hệ thống RAG.

## Đọc xong, bạn sẽ học được
- Biết cách nạp dữ liệu từ nhiều nguồn (PDF, Word, bảng tính, cơ sở dữ liệu, ảnh, âm thanh, video) bằng OCR, speech-to-text và mô hình đa phương thức.
- Biết cách chọn chiến lược chunking, gắn metadata, chọn embedding model, rồi lưu và tìm kiếm vector trên FAISS, Chroma hoặc PostgreSQL/pgvector, kể cả hybrid search và đánh index.
- Áp dụng được các kỹ thuật retrieval nâng cao: HyDE, multiquery, query routing, auto-merging, sentence window, reranking và tách truy vấn phức tạp thành truy vấn con.
- Tự xây được agentic RAG bằng function calling, MCP, OpenAI Agents SDK và LangGraph, cũng như Graph RAG trên Neo4j với truy vấn Cypher.
- Đánh giá được hệ thống RAG bằng context precision@k, faithfulness (LLM-as-a-Judge), response relevancy và dữ liệu kiểm thử tổng hợp.
- Nên biết trước: Python cơ bản, có làm quen với API của LLM. Một số recipe cần PostgreSQL, Neo4j và API key trả phí (OpenAI, Gemini, Anthropic).
