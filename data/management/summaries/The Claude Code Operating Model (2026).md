---
stem: The Claude Code Operating Model (2026)
by: claude
model: non-claude
date: 2026-11-14 00:30
---

# The Claude Code Operating Model (2026)

## Lĩnh vực
- AI Agents/AI-Assisted Software Engineering/Harness Engineering
- AI Agents/Agent Platforms & Infrastructure/Agent Memory & Skills
- AI Agents/Multi-Agent Systems
- AI Agents/Agent Protocols & Tools

## Cấp độ
Trung cấp

## Tag
Claude Code, CLAUDE.md, Agent Skills, Subagents, MCP, Hooks, Claude Agent SDK, Progressive disclosure

## Sách nói về
Cẩm nang thực hành, xem Claude Code là một agent framework chứ không chỉ là trợ lý dòng lệnh. Chương 1 trình bày mô hình bốn lớp: bộ nhớ CLAUDE.md, các thành phần mở rộng, tích hợp với bên ngoài và Agent SDK. Bên dưới bốn lớp này là harness và agentic loop.

Các chương tiếp theo đi sâu vào hệ bộ nhớ năm lớp và cách viết CLAUDE.md cho dự án React, Node.js, Python. Sau đó là thiết kế Skills với progressive disclosure, cơ chế kích hoạt, allowed-tools và truyền tham số. Chương 4 bàn về việc giao việc cho subagent theo các chế độ read-only, song song, pipeline và chi phí token. Mục lục có sẵn chỉ đến chương 4. Theo tiêu đề phụ, các chương sau bàn về MCP, Hooks, điều phối agent và cách dùng SDK.

## Đọc xong, bạn sẽ học được
- Hiểu kiến trúc bốn lớp của Claude Code (bộ nhớ, mở rộng, tích hợp, SDK) và biết chọn thành phần phù hợp cho từng nhu cầu.
- Biết cách viết CLAUDE.md theo khung WHY/WHAT/HOW, dùng conditional rules và cấu hình bộ nhớ cho dự án React, Node.js, Python.
- Tự xây được Skill có YAML frontmatter, có description để kích hoạt đúng lúc, dùng allowed-tools để giới hạn quyền và nhận tham số qua $ARGUMENTS.
- Biết tổ chức Skill theo progressive disclosure, để SKILL.md làm "bộ định tuyến" dưới 500 dòng nhằm tiết kiệm ngữ cảnh.
- Biết giao việc cho subagent theo chế độ read-only, execution, song song hoặc pipeline và tính đến chi phí token.
- Nên biết trước: kinh nghiệm lập trình, quen dùng dòng lệnh và đã dùng Claude Code ở mức cơ bản.
