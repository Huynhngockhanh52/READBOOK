---
stem: Harness Patterns for Agentic AI with Claude Code and Hermes Agent (2026)
by: claude
model: non-claude
date: 2026-11-20 10:39
---

# Harness Patterns for Agentic AI with Claude Code and Hermes Agent (2026)

## Lĩnh vực
- AI Agents/AI-Assisted Software Engineering/Harness Engineering
- AI Security/AI for Cybersecurity/Defensive AI
- AI Security/Security of AI Systems/Agentic AI Security
- AI Agents/Agent Platforms & Infrastructure/Agent Memory & Skills

## Cấp độ
Chuyên sâu

## Tag
Claude Code, Hermes Agent, Agent loop, Tool contract, Guardrails, Context window, Hooks, Multi-agent

## Sách nói về
Đây là sách chuyên khảo về các pattern thiết kế lớp harness. Harness là phần hệ thống bao quanh mô hình, gồm vòng lặp chạy agent, tool, quyền hạn và context. Lớp này quyết định agent có tin cậy, an toàn và đưa vào production được hay không. Sách đối chiếu hai hệ thống là Claude Code và Hermes Agent. Mỗi chương theo cùng một khuôn: tóm tắt pattern, cách từng hệ thống hiện thực nó, so sánh song song, khi nào nên dùng cách nào, và cách áp dụng vào một agent an ninh mạng phòng thủ.

Mười hai chương mở đầu bằng khái niệm harness, tool contract và vòng lặp truy vấn của agent. Tiếp theo là hệ thống quyền và guardrail, điều phối thực thi tool, quản lý context ở quy mô lớn và phối hợp nhiều agent. Các chương sau bàn về bộ nhớ và lưu trạng thái, observability và gỡ lỗi, triển khai production, tự động hoá bằng hook và hệ thống skill. Riêng chương skill không có phần áp dụng phòng thủ.

## Đọc xong, bạn sẽ học được
- Hiểu harness gồm những lớp nào và vì sao nhiều lỗi của agent trong production nằm ở lớp này chứ không nằm ở prompt hay mô hình.
- Biết cách thiết kế tool contract, vòng lặp agent và cơ chế điều phối thực thi tool, kể cả khi agent cha và agent con cùng làm việc trên một tài nguyên.
- Biết cách dựng hệ thống quyền và guardrail để kiểm soát side effect, đồng thời quản lý context, bộ nhớ và trạng thái cho phiên chạy dài.
- Phân tích được cách Claude Code và Hermes Agent hiện thực cùng một pattern, để chọn cách phù hợp cho hệ thống của mình.
- Biết dùng observability, hook và skill để gỡ lỗi, tự động hoá và mở rộng agent, rồi áp dụng các pattern này khi xây agent an ninh mạng phòng thủ.
- Nên biết trước: kinh nghiệm lập trình, đã từng xây ứng dụng LLM hoặc dùng coding agent, và hiểu cơ bản về tool calling.
