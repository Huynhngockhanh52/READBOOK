---
stem: Agent Skills Architecture Guide (2026)
by: claude
model: non-claude
date: 2026-11-14 00:02
---

# Agent Skills Architecture Guide (2026)

## Lĩnh vực
- AI Agents/Agent Platforms & Infrastructure/Agent Memory & Skills
- AI Agents/AI-Assisted Software Engineering/Harness Engineering

## Cấp độ
Trung cấp

## Tag
SKILL.md, AGENTS.md, Codex, Claude Code, Hermes Agent, KiloCode, Subagent, Self-hosted LLM

## Sách nói về
Đây là một cẩm nang ngắn, dài 20 trang và cập nhật tháng 5/2026, hướng dẫn tổ chức skill cho coding agent theo hướng Codex-first. Tài liệu coi bộ cấu hình agent như một "hệ điều hành nhỏ". AGENTS.md giữ quy tắc lâu dài của repo, `skills/<name>/SKILL.md` chứa các năng lực dùng lại được. Thư mục `.agent/` chứa role, playbook, prompt và cổng review. Command folder của Claude Code được quy đổi thành skill hoặc playbook.

Các phần sau giải thích cơ chế nạp skill và so sánh cấu trúc thư mục của Codex, Hermes Agent, KiloCode và Claude Code. Sách cũng trình bày frontmatter của SKILL.md, thứ tự ưu tiên khi nạp và cách nối thư mục agent vào runtime điều phối. Tiếp theo là cấu hình model tự host, cách xử lý skill không đăng ký được và cách cài skill bên ngoài. Phụ lục có một skill dùng để cài skill mới và một mẫu AGENTS.md.

## Đọc xong, bạn sẽ học được
- Hiểu vai trò và ranh giới giữa AGENTS.md, SKILL.md, `.agent/` và slash command, từ đó biết đặt từng loại chỉ dẫn vào đâu.
- Biết cách viết SKILL.md với frontmatter đúng chuẩn và sắp xếp các thư mục con của một skill.
- Biết cách dựng khung `.agent/` gồm các role (architect, implementer, reviewer, tester), playbook và prompt để giao việc rồi review.
- So sánh được cấu trúc thư mục và thứ tự nạp skill giữa Codex, Hermes Agent, KiloCode và Claude Code.
- Biết cách tìm ra lý do skill không được nhận, cài skill từ bên ngoài và cấu hình agent chạy với model tự host.
- Nên biết trước: đã dùng ít nhất một coding agent chạy trên dòng lệnh (Codex, Claude Code…), quen với Git repo và cú pháp Markdown/YAML.
