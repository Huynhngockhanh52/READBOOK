---
stem: Vector Databases (2026)
by: claude
model: non-claude
date: 2026-11-20 10:47
---

# Vector Databases (2026)

## Lĩnh vực
- Data Science & Engineering/Databases
- Large Language Models/Retrieval-Augmented Generation
- Machine Learning & Deep Learning/Natural Language Processing

## Cấp độ
Trung cấp

## Tag
FAISS, pgvector, SQLite VSS, HNSW, Word2Vec, Ollama, FastAPI, Python

## Sách nói về
Sách thực hành về cơ sở dữ liệu vector, đi từ khái niệm đến các dự án hoàn chỉnh bằng Python. Phần đầu giải thích vì sao cần kiểu dữ liệu vector và tìm kiếm tương đồng. Sách so sánh vector database với SQL và NoSQL, rồi trình bày cách kết hợp metadata với vector. Tiếp theo là embedding, đi từ Word2Vec, Doc2Vec đến embedding model dựa trên Transformer. Sau đó sách giới thiệu các loại index của FAISS, quantization, bài toán ANN và HNSW.

Phần còn lại là chuỗi dự án. Dự án đầu tiên tìm kiếm ngữ nghĩa trên bài Reddit bằng SQLite. Tiếp theo là hệ tìm kiếm bài báo ArXiv dùng pgvector và đóng gói bằng Docker. Sách cũng xây một hệ RAG chạy cục bộ với SQLite VSS và Ollama, cùng một hệ RAG khoa học trên PostgreSQL. Dự án cuối là hệ tìm kiếm và RAG trên lịch sử hội thoại, có web API viết bằng FastAPI.

## Đọc xong, bạn sẽ học được
- Hiểu vector database khác SQL và NoSQL ở điểm nào, và khi nào nên dùng kiến trúc lai kết hợp metadata với vector.
- Hiểu cách embedding biểu diễn ngữ nghĩa, từ Word2Vec, Doc2Vec đến embedding model hiện đại, và tự làm phép toán vector với Word2Vec.
- Biết cách chọn index FAISS, dùng quantization và HNSW cho bài toán tìm kiếm láng giềng gần đúng (ANN).
- Tự xây hệ tìm kiếm ngữ nghĩa với SQLite và pgvector: thiết kế schema, sinh và lưu embedding, lập index và cập nhật index tăng dần.
- Tự xây pipeline RAG chạy cục bộ với Ollama: chia nhỏ văn bản (chunking), dùng hybrid search, đưa ngữ cảnh vào LLM và cung cấp dịch vụ qua FastAPI.
- Nên biết trước: Python và SQL cơ bản; biết Docker sẽ dễ triển khai các dự án hơn.
