---
stem: Evals for AI Engineers (2026)
by: claude
model: non-claude
date: 2026-11-20 10:38
---

# Evals for AI Engineers (2026)

## Lĩnh vực
- Large Language Models/LLM Foundations & Architecture/LLM Evaluation
- AI Agents/Agent Evaluation & Observability
- Large Language Models/Retrieval-Augmented Generation
- Large Language Models/LLMOps & Serving

## Cấp độ
Trung cấp

## Tag
LLM-as-Judge, Error analysis, Open coding, Inter-annotator agreement, Tool calling, Multi-turn, CI/CD, Python

## Sách nói về
Sách thực hành về đánh giá (evals) cho ứng dụng và agent dùng LLM. Đầu ra của LLM thường chủ quan và phụ thuộc ngữ cảnh, nên không kiểm thử được như phần mềm thông thường. Phần nền tảng trình bày vòng đời đánh giá, mô hình ba "khoảng cách" (three gulfs) và các thành phần của agent.

Phần Analyze dạy phân tích lỗi: đọc trace, gán nhãn bằng open coding và axial coding, cho nhiều người cùng gán nhãn và đo độ đồng thuận. Phần Measure xây evaluator tự động và LLM-as-judge, ước lượng tỉ lệ thành công thật khi judge còn sai, rồi áp dụng cho hội thoại nhiều lượt, RAG và agent dùng tool. Phần cuối bàn về CI/CD, giám sát online và giao diện để người review trace.

## Đọc xong, bạn sẽ học được
- Hiểu vì sao đánh giá ứng dụng LLM khác kiểm thử phần mềm truyền thống, và cách đi theo vòng lặp phân tích, đo lường, cải tiến.
- Biết cách phân tích lỗi từ trace bằng open coding và axial coding để có bộ failure mode có cấu trúc, và đo độ đồng thuận khi nhiều người cùng gán nhãn.
- Tự xây và tinh chỉnh được LLM-as-judge trên các tập dữ liệu tách riêng, rồi dùng Python ước lượng tỉ lệ thành công thật khi judge còn sai.
- Biết cách đánh giá hội thoại nhiều lượt, chất lượng retrieval và cách chia chunk trong RAG, tool call và trace nhiều bước của agent.
- Biết cách đưa eval vào CI/CD để chặn regression, giám sát online và chọn trace đáng đưa cho người review.
- Nên biết trước: đã từng xây ứng dụng dùng LLM, nắm prompting cơ bản và đọc được Python.
