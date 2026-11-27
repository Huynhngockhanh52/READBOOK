---
stem: Agentic Coding with OpenAI Codex CLI (2026)
by: claude
model: non-claude
date: 2026-11-20 10:29
---

# Agentic Coding with OpenAI Codex CLI (2026)

## Lĩnh vực
- AI Agents/AI-Assisted Software Engineering/Vibe Coding & Agentic Engineering
- AI Agents/AI-Assisted Software Engineering/Harness Engineering
- Large Language Models/Context Engineering
- Large Language Models/Prompt Engineering

## Cấp độ
Trung cấp

## Tag
Codex CLI, OpenAI, AGENTS.md, Sandboxing, Approval modes, Reasoning effort, Sub-agent, Context window

## Sách nói về
Đây là sách thực hành về lập trình theo kiểu agentic với OpenAI Codex CLI, một agent lập trình chạy trong terminal. Tác giả viết từ kinh nghiệm dùng công cụ này hằng ngày. Phần "Grounding" giải thích Codex CLI khác autocomplete ở điểm nào. Phần này cũng hướng dẫn cài đặt, xác thực, chạy phiên đầu tiên và phân biệt `codex` với `codex exec`. Sau đó là cách viết prompt, chỉnh reasoning effort và viết AGENTS.md, có phân tích repo openai/codex làm ví dụ.

Phần "Guardrails" bàn về approval mode, sandbox ở mức kernel và named profile. Phần này cũng hướng dẫn chọn model theo vai trò, kết hợp nhà cung cấp cloud với model chạy local, và quản lý context window bằng resume/fork thread, /compact và sub-agent. Mỗi chương có mục tiêu học và bài tập. Mục lục được cung cấp chỉ đến chương context window, nên chưa thấy nội dung các phần sau.

## Đọc xong, bạn sẽ học được
- Hiểu Codex CLI khác trợ lý autocomplete ở đâu, biết cài đặt, xác thực, và biết khi nào dùng `codex` tương tác, khi nào dùng `codex exec`.
- Biết cách viết prompt cho agent, chỉnh reasoning effort, sửa hướng giữa phiên và đưa ngữ cảnh dùng lâu dài ra khỏi prompt.
- Tự viết được AGENTS.md cho repo đơn lẻ và monorepo theo file map pattern, tránh các lỗi thường gặp.
- Biết chọn approval mode, cấu hình sandbox và named profile để giới hạn quyền đọc, ghi file và truy cập mạng của agent.
- Biết chọn model theo vai trò và giữ context window gọn bằng resume/fork thread, /compact và giao việc cho sub-agent.
- Nên biết trước: có kinh nghiệm lập trình, quen dùng terminal và Git.
