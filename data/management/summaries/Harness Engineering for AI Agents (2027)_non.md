---
stem: Harness Engineering for AI Agents (2027)_non
by: claude
model: non-claude
date: 2026-11-14 00:23
---

# Harness Engineering for AI Agents (2027)_non

## Lĩnh vực
- AI Agents/AI-Assisted Software Engineering/Harness Engineering
- AI Agents/Agent Platforms & Infrastructure/Agent Memory & Skills

## Cấp độ
Trung cấp

## Tag
LLM, Stateful agent, State management, Agent architecture, Runtime scaffolding, Agentic systems

## Sách nói về
Đây là bản đọc sớm (O'Reilly Early Release) của Nicole Koenigstein về harness engineering, tức thiết kế phần hệ thống bao quanh LLM để mô hình chạy được như một agent. Sách chưa hoàn chỉnh, hiện mới có 2 chương. Chương 1 lập luận rằng mô hình chưa phải là cả hệ thống, và harness không chỉ là một lớp wrapper gọi API.

Chương 2 coi harness là nền tảng có trạng thái (stateful substrate) của hệ agent. Chương này nói về cách ghép các thành phần rời thành một harness thống nhất và cách state di chuyển qua harness. Mục lục dự kiến cho thấy các chương sau sẽ bàn về skills, instructions, runtime scaffolding, cách biên dịch skill theo phạm vi context và danh tính của agent. Những chương này chưa phát hành.

## Đọc xong, bạn sẽ học được
- Hiểu vì sao cách một agent hoạt động phụ thuộc vào cả hệ thống bao quanh, không chỉ vào bản thân LLM.
- Phân biệt được một harness thực sự với một lớp wrapper chỉ gọi API.
- Biết cách nhìn harness như nền tảng có trạng thái, nơi các thành phần rời được ghép thành một hệ agent thống nhất.
- Lần theo được đường đi của state qua các thành phần của harness.
- Nên biết trước: kiến thức cơ bản về LLM và cách xây agent (prompt, tool calling). Phần skills, runtime scaffolding và danh tính agent chưa có, nên cần chờ các bản cập nhật sau.
