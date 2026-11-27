---
stem: AI Agents on AWS (2026)
by: claude
model: non-claude
date: 2026-11-13 20:42
---

# AI Agents on AWS (2026)

## Lĩnh vực
- AI Agents/Agent Platforms & Infrastructure/Cloud Agent Platforms
- AI Agents/Multi-Agent Systems
- AI Agents/Agent Protocols & Tools
- Cloud & DevOps/Cloud Platforms/AWS
- Large Language Models/Context Engineering

## Cấp độ
Cơ bản

## Tag
Amazon Bedrock AgentCore, Strands Agents, MCP, A2A, LangGraph, SageMaker Studio, Agent memory, Supervisor-worker

## Sách nói về
Sách thực hành nhập môn về xây dựng AI agent trên AWS. Chương đầu giải thích RAG và agent là gì, giới thiệu bộ dịch vụ agent của AWS và con đường từ một LLM đơn lẻ tới hệ nhiều agent. Chương này cũng trình bày hai giao thức MCP và A2A, rồi cho viết một agent "Hello World" bằng Strands SDK trên SageMaker Studio.

Các chương sau hướng dẫn cho agent dùng tool: tool cộng đồng làm sẵn, tool tích hợp AWS, tool tự viết, Strands Agent Builder và LangChain. Tiếp theo là xây bộ nhớ ngắn hạn và dài hạn, kèm bài lab dùng Amazon Bedrock AgentCore Memory với LangGraph. Sau đó sách chuyển sang các mẫu đa agent như supervisor-worker và agent-as-a-tool. Mục lục được cung cấp chỉ đến đầu chương 4, nên các chương sau chưa được tóm tắt ở đây.

## Đọc xong, bạn sẽ học được
- Hiểu điểm khác nhau giữa RAG, agent và hệ đa agent, và biết MCP, A2A dùng để làm gì khi nối agent với tool và với các agent khác.
- Biết cách dựng môi trường trên Amazon SageMaker Studio và viết agent đầu tiên bằng Strands Agents SDK.
- Biết cách biến một hàm thành tool, dùng tool làm sẵn, gọi dịch vụ AWS và tự viết tool cho agent bằng Strands hoặc LangChain.
- Thiết kế được bộ nhớ ngắn hạn, dài hạn có cấu trúc và dài hạn ngữ nghĩa cho agent, rồi dùng AgentCore Memory (namespace, memory strategy) với LangGraph để agent nhớ được qua nhiều phiên.
- Áp dụng được mẫu supervisor-worker và agent-as-a-tool, đồng thời hiểu cái lợi, cái thiệt và cách dữ liệu chạy trong hệ nhiều agent.
- Nên biết trước: Python cơ bản và có tài khoản AWS để chạy ví dụ.
