---
stem: RAG from First Principles (2026)
by: claude
model: non-claude
date: 2026-11-20 10:46
---

# RAG from First Principles (2026)

## Lĩnh vực
- Large Language Models/Retrieval-Augmented Generation
- Large Language Models/LLM Application Development

## Cấp độ
Trung cấp

## Tag
LangChain, LlamaIndex, LlamaHub, Unstructured, Document loader, OCR, Multimodal LLM, Python

## Sách nói về
Sách thực hành dày 610 trang về xây dựng hệ thống RAG. Dữ liệu chỉ có mục lục chương 1, Data Import. Chương này bàn việc parse có phụ thuộc vào loại file hay không. Sau đó sách hướng dẫn đọc file TXT và cả thư mục bằng document loader của LangChain, đọc tài liệu bằng LlamaIndex và lấy bản ghi từ cơ sở dữ liệu qua LlamaHub.

Chương này cũng dùng công cụ unstructured cho nhiều loại tài liệu và JSON loader để lấy ra các phần tử cụ thể. Sách còn chỉ cách đọc chữ từ ảnh và slide PPT, và dùng mô hình lớn để parse cùng lúc cả ảnh lẫn chữ. Các chương sau không có trong dữ liệu; theo tên sách, nhiều khả năng sách đi tiếp các khâu sau của pipeline RAG. Tóm tắt dựa trên thông tin chung về sách.

## Đọc xong, bạn sẽ học được
- Hiểu vì sao cách parse dữ liệu phụ thuộc vào loại file, ở khâu nạp dữ liệu đầu tiên của pipeline RAG.
- Biết cách dùng document loader của LangChain để đọc một file TXT hoặc cả thư mục thành các document object.
- Biết cách dùng LlamaIndex để đọc tài liệu trong thư mục và dùng connector từ LlamaHub để lấy bản ghi từ cơ sở dữ liệu.
- Biết cách dùng unstructured và JSON loader để lấy văn bản và trích từng phần tử cụ thể từ nhiều định dạng tài liệu.
- Biết cách lấy chữ từ ảnh và slide PPT, và dùng mô hình đa phương thức để parse cùng lúc cả hình lẫn chữ.
- Nên biết trước: Python cơ bản và khái niệm LLM; các chương sau chương 1 không có trong dữ liệu nên chưa rõ những kỹ năng còn lại.
