---
stem: Context Engineering (2026) MEAP
by: claude
model: non-claude
date: 2026-11-14 00:00
---

# Context Engineering (2026) MEAP

## Lĩnh vực
- Large Language Models/Context Engineering
- Large Language Models/Retrieval-Augmented Generation
- AI Agents/Agent Protocols & Tools

## Cấp độ
Trung cấp

## Tag
Context window, System prompt, Agent skills, Agentic RAG, Knowledge graph, Function calling, MCP, Cache-augmented generation

## Sách nói về
Đây là bản đọc sớm (MEAP V01) của Manning về context engineering, tức cách chọn, sắp xếp và cập nhật thông tin đưa cho LLM lúc suy luận sao cho vừa context window. Sách chưa hoàn chỉnh: hiện có 4 chương và 2 phụ lục. Chương 1 kể quá trình đi từ gọi LLM đơn lẻ đến workflow, agent và hệ agentic. Chương này cũng chỉ ra những giới hạn của LLM khiến cần đến context engineering, rồi phân loại các nguồn context.

Ba chương sau lần lượt nói về từng nguồn. Chương 2 bàn về instruction: system prompt, agent skills và instruction artifact. Chương 3 bàn về tri thức bên ngoài: RAG, knowledge graph, hybrid RAG, agentic RAG, vectorless RAG, cache-augmented generation và context stuffing. Chương 4 bàn về tool: function calling, CLI, agent protocol và MCP. Mỗi chương có phần thực hành. Phụ lục A liệt kê các thành phần của hệ sinh thái AI, từ vector database đến observability và governance.

## Đọc xong, bạn sẽ học được
- Hiểu context engineering là gì và vì sao các giới hạn của LLM khiến nó cần thiết; phân loại được các nguồn context: instruction, tri thức bên ngoài, tool, memory, state và prompt người dùng.
- Biết cách viết system prompt, sắp xếp agent skills và instruction artifact để điều khiển cách agent làm việc.
- Phân biệt được các cách đưa tri thức vào context (RAG cơ bản, knowledge graph, hybrid RAG, agentic RAG, vectorless RAG, cache-augmented generation, context stuffing) và biết khi nào nên dùng cách nào.
- Biết cách cho agent dùng tool qua function calling, CLI và giao thức MCP.
- Biết vai trò của từng nhóm công cụ trong hệ sinh thái AI (framework, vector database, embedding model, MCP server, orchestration, observability) để chọn đúng nhóm khi xây hệ thống.
- Nên biết trước: lập trình cơ bản và đã từng gọi LLM qua API. Sách nhắc memory và state là nguồn context nhưng chưa có chương riêng cho hai phần này.
