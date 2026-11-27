---
stem: Context Engineering for Multi-Agent Systems (2025)
by: claude
model: non-claude
date: 2026-11-14 00:17
---

# Context Engineering for Multi-Agent Systems (2025)

## Lĩnh vực
- Large Language Models/Context Engineering
- AI Agents/Multi-Agent Systems
- Large Language Models/Retrieval-Augmented Generation
- AI Agents/Agent Protocols & Tools

## Cấp độ
Trung cấp

## Tag
Python, MCP, Semantic Role Labeling, Pinecone, OpenAI API, Context reduction, Prompt injection, Guardrails

## Sách nói về
Đây là sách thực hành, code bằng Python, về context engineering cho hệ nhiều agent. Sách mở đầu bằng năm cấp độ ngữ cảnh, đi từ prompt trống đến "semantic blueprint" dựng bằng Semantic Role Labeling (SRL). Tiếp theo, sách xây một hệ nhiều agent trao đổi qua MCP, rồi một hệ dual RAG có kho ngữ cảnh và kho tri thức riêng.

Phần chính lắp ráp và gia cố một Context Engine kiểu "glass-box", tức là xem và truy vết được từng bước. Engine được module hoá và có thêm agent Summarizer để rút gọn ngữ cảnh. Các chương sau bổ sung RAG độ chính xác cao kèm phòng thủ cho agent, kiểm duyệt nội dung và meta-controller điều khiển theo chính sách. Engine được áp dụng vào trợ lý nghiên cứu, trợ lý tuân thủ pháp lý và công cụ marketing. Sách kết thúc bằng phần đưa hệ thống lên production và một phụ lục tham chiếu.

## Đọc xong, bạn sẽ học được
- Hiểu prompt engineering khác context engineering ở đâu, và biết dùng SRL để dựng ngữ cảnh có cấu trúc cho LLM.
- Biết cách xây hệ nhiều agent giao tiếp qua MCP, có xử lý lỗi và kiểm tra dữ liệu.
- Tự xây được pipeline dual RAG: nạp dữ liệu ngữ cảnh và tri thức vào vector store, rồi truy xuất có trích nguồn.
- Tự lắp ráp và module hoá được một Context Engine có lập kế hoạch, thực thi và truy vết từng bước.
- Biết cách giảm token bằng agent Summarizer, thêm kiểm duyệt, chống dữ liệu độc hại và đặt guardrail theo chính sách trước khi đưa lên production.
- Nên biết trước: lập trình Python, cách gọi API của LLM và khái niệm cơ bản về embedding và RAG.
