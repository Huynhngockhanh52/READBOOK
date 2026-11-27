---
stem: AI Agents in Action, Second Edition (2026)
by: claude
model: non-claude
date: 2026-11-20 10:27
---

# AI Agents in Action, Second Edition (2026)

## Lĩnh vực
- AI Agents/Agent Foundations
- AI Agents/Agent Protocols & Tools
- AI Agents/Multi-Agent Systems
- AI Agents/Agent Platforms & Infrastructure/Agent Memory & Skills
- AI Agents/Agent Evaluation & Observability

## Cấp độ
Trung cấp

## Tag
MCP, OpenAI Agents SDK, RAG, Vector database, Prompt engineering, Guardrails, Phoenix, Docker

## Sách nói về
Đây là ấn bản thứ hai của một cuốn sách thực hành về thiết kế và xây dựng AI agent. Sách đi theo mô hình năm lớp chức năng của một agent: persona, hành động và công cụ, suy luận và lập kế hoạch, tri thức và bộ nhớ, đánh giá và phản hồi. Phần đầu giải thích LLM và prompt engineering, rồi hướng dẫn dựng agent bằng OpenAI Agents SDK. Sau đó sách tích hợp tool qua Model Context Protocol (MCP), gồm cả việc dùng MCP server có sẵn và tự viết MCP server.

Các chương giữa đi qua kiến trúc multi-agent có handoff và guardrail, các mẫu reasoning/planning, RAG dùng vector database và bộ nhớ cho agent. Tiếp theo là đánh giá agent bằng test-driven development và Phoenix, rồi đóng gói Docker để triển khai, có tính đến bảo mật và quản trị. Phần cuối bàn về agentic loop, agent nhận thức có metacognition và các mẹo rút từ thực tế. Mỗi chương đều có bài tập.

## Đọc xong, bạn sẽ học được
- Hiểu mô hình năm lớp chức năng của agent và phân biệt được agent với assistant và cách dùng LLM thông thường.
- Biết cách dựng agent bằng OpenAI Agents SDK, kết nối tool qua MCP server có sẵn và tự viết MCP server riêng.
- Thiết kế được hệ multi-agent theo kiểu dây chuyền, hub-and-spoke hoặc nhóm cộng tác, có handoff và guardrail để kiểm soát luồng.
- Tự xây được agent RAG dùng vector database và thêm bộ nhớ cho agent qua MCP.
- Biết cách đánh giá agent bằng test-driven development, critic agent và Phoenix, rồi đóng gói bằng Docker để đưa vào production.
- Nên biết trước: lập trình Python cơ bản và khái niệm chung về LLM; cần cài Node.js để chạy một số MCP server trên máy.
