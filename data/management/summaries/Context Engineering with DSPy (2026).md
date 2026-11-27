---
stem: Context Engineering with DSPy (2026)
by: claude
model: non-claude
date: 2026-11-14 00:04
---

# Context Engineering with DSPy (2026)

## Lĩnh vực
- Large Language Models/Context Engineering
- Large Language Models/Prompt Engineering
- Large Language Models/LLM Foundations & Architecture/LLM Evaluation
- AI Agents/Agent Foundations

## Cấp độ
Trung cấp

## Tag
DSPy, Python, Prompt optimization, LLM-as-a-Judge, ReAct, RAG, MLflow, FastAPI

## Sách nói về
Đây là sách thực hành về context engineering, tức cách đưa cho LLM đúng thông tin, đúng định dạng, đúng lúc. Công cụ chính của sách là framework DSPy. Phần mở đầu so sánh context engineering với prompt engineering và nêu các kiểu lỗi khi context dài như context rot. Tiếp theo sách giới thiệu các khái niệm lõi của DSPy (signature, module, evaluation, optimizer) và một quy trình tám bước để xây một chương trình.

Các chương giữa nói về cách thu thập dataset, thiết kế metric đánh giá, các loại optimizer và cách viết module, adapter riêng. Phần sau hướng dẫn xây agent ReAct có retrieval và memory, đi qua bảy use case thực tế rồi đưa vào production với MLflow, FastAPI và Gradio. Chương cuối dùng DSPy để tối ưu coding agent.

## Đọc xong, bạn sẽ học được
- Hiểu context engineering khác prompt engineering ở đâu và nhận ra các kiểu lỗi khi context dài.
- Biết cách xây một chương trình DSPy theo tám bước: viết signature, ghép module, lập baseline, tối ưu rồi thử lại.
- Biết cách thu thập dataset (error analysis, synthetic bootstrapping) và thiết kế metric, từ so khớp chuỗi đến LLM-as-a-Judge và panel of judges.
- Chọn và dùng đúng optimizer cho từng bài toán: few-shot, instruction, fine-tuning hoặc ensemble.
- Tự xây agent ReAct có retrieval và memory, triển khai nó với MLflow, FastAPI, Gradio, và tối ưu file SKILL.md cho coding agent.
- Nên biết trước: lập trình Python và cách gọi API của LLM ở mức cơ bản.
