---
stem: Vector Databases (for . .) (2026)
by: claude
model: non-claude
date: 2026-11-20 10:48
---

# Vector Databases (for . .) (2026)

## Lĩnh vực
- Data Science & Engineering/Databases
- Large Language Models/Retrieval-Augmented Generation
- Machine Learning & Deep Learning/Natural Language Processing

## Cấp độ
Trung cấp

## Tag
Embeddings, FAISS, HNSW, pgvector, PostgreSQL, SQLite VSS, Ollama, FastAPI

## Sách nói về
Đây là sách thực hành về cơ sở dữ liệu vector cho lập trình viên trung cấp. Sách đi theo trình tự khái niệm, công cụ, rồi ứng dụng. Tác giả chọn cách dùng cơ sở dữ liệu lai: thêm extension vector vào SQLite3 và PostgreSQL để quản lý dữ liệu cá nhân ngay trên máy. Phần đầu so sánh vector database với SQL và NoSQL, giải thích embedding từ Word2Vec, Doc2Vec đến Transformer, rồi trình bày tìm kiếm tương đồng với FAISS: quantization, bài toán ANN và chỉ mục HNSW.

Phần sau gồm các dự án hoàn chỉnh: semantic search trên bài viết Reddit, hệ tìm bài báo ArXiv bằng pgvector, hai hệ RAG (SQLite VSS với Ollama, PostgreSQL với pgvector) và hệ tìm kiếm kèm RAG trên lịch sử hội thoại. Theo lời nói đầu, sách kết thúc bằng đề xuất chuẩn hoá một Vector Query Language theo kiểu SQL.

## Đọc xong, bạn sẽ học được
- Hiểu khi nào cần vector database, và cách nó khác SQL, NoSQL hoặc kết hợp với dữ liệu có cấu trúc.
- Hiểu cách tạo embedding bằng Word2Vec, Doc2Vec và embedding model, và tự làm phép toán vector trên từ.
- Biết cách chọn chỉ mục FAISS, áp dụng quantization và HNSW cho tìm kiếm láng giềng gần đúng.
- Biết cách thiết kế schema, sinh và lưu embedding, dựng chỉ mục vector trong SQLite và pgvector, kể cả indexing tăng dần.
- Tự xây được hệ RAG chạy cục bộ với Ollama, gồm chunking, hybrid search và API FastAPI, đóng gói bằng Docker.
- Nên biết trước: Python, SQL cơ bản và cách làm việc với PostgreSQL hoặc SQLite.
