---
stem: Hands-On Large Language Models (2024)
by: claude
model: non-claude
date: 2026-11-14 00:23
---

# Hands-On Large Language Models (2024)

## Lĩnh vực
- Large Language Models/LLM Application Development
- Large Language Models/LLM Foundations & Architecture/Transformers
- Large Language Models/LLM Foundations & Architecture/Pretraining & Fine-tuning
- Large Language Models/Retrieval-Augmented Generation
- Machine Learning & Deep Learning/Natural Language Processing

## Cấp độ
Trung cấp

## Tag
Python, Hugging Face Transformers, Embeddings, Sentence Transformers, BERTopic, LangChain, LoRA/QLoRA, CLIP

## Sách nói về
Đây là sách thực hành của Jay Alammar và Maarten Grootendorst về LLM. Sách giải thích bằng trực giác và hình minh hoạ trước, rồi mới đến code Python chạy được trên Google Colab. Phần I đi từ bag-of-words đến dense embedding, attention và Transformer. Phần này cũng phân biệt mô hình encoder-only với decoder-only, rồi đi sâu vào token, embedding và cấu trúc bên trong một LLM.

Phần II dùng mô hình pretrained để phân loại văn bản, phân cụm và topic modeling. Phần này còn gồm prompt engineering, các kỹ thuật sinh văn bản nâng cao (chain, memory, agent), semantic search, RAG và LLM đa phương thức. Phần III hướng dẫn tạo mô hình embedding, fine-tune mô hình biểu diễn cho bài toán phân loại và fine-tune mô hình sinh.

## Đọc xong, bạn sẽ học được
- Hiểu cách tokenizer, embedding, attention và Transformer vận hành bên trong LLM, và phân biệt được mô hình kiểu BERT với kiểu GPT.
- Biết cách dùng mô hình pretrained và embedding để phân loại văn bản, phân cụm và trích chủ đề bằng BERTopic.
- Biết cách viết prompt có cấu trúc, và dùng LangChain xây chain, memory và agent để điều khiển đầu ra của mô hình sinh.
- Tự xây được hệ thống semantic search và pipeline RAG có dense retrieval và reranking.
- Biết cách huấn luyện mô hình embedding bằng contrastive learning, và fine-tune mô hình sinh bằng LoRA/QLoRA cùng preference tuning (DPO).
- Nên biết trước: lập trình Python và machine learning cơ bản; cần GPU để chạy ví dụ (Google Colab là đủ).
