---
stem: Harness Engineering for Claude (2026)
by: claude
model: non-claude
date: 2026-11-14 00:25
---

# Harness Engineering for Claude (2026)

## Lĩnh vực
- AI Agents/AI-Assisted Software Engineering/Harness Engineering
- Large Language Models/Context Engineering
- AI Agents/Multi-Agent Systems

## Cấp độ
Trung cấp

## Tag
Claude Code, Query loop, Tool permissions, CLAUDE.md, Autocompact, Subagent, Hooks, Prompt caching

## Sách nói về
Sách phân tích thiết kế harness engineering, lấy mã nguồn Claude Code làm ví dụ xuyên suốt. Đây không phải sách hướng dẫn sử dụng hay giới thiệu tính năng. Sách xoay quanh một câu hỏi: khi model viết code đã được cắm vào terminal, repository và quy trình làm việc của nhóm, làm sao giữ nó không kéo cả hệ thống chệch hướng?

Các chương lần lượt bàn về prompt như một control plane có tầng ưu tiên, query loop với trạng thái, xử lý ngắt và điều kiện dừng, rồi đến tool và phân quyền (kèm lý do Bash bị kiểm soát chặt nhất). Tiếp theo là quản lý context qua CLAUDE.md, MEMORY.md và autocompact, các cách phục hồi khi gặp lỗi, multi-agent với bước kiểm chứng độc lập, và cách đưa vào dùng trong nhóm. Chương cuối đúc kết mười nguyên tắc.

## Đọc xong, bạn sẽ học được
- Hiểu vì sao prompt là control plane có tầng ưu tiên chứ không phải "tính cách" của model, và năm lớp harness mà Claude Code dùng để giữ model đi đúng hướng.
- Biết cách thiết kế query loop có quản lý trạng thái, xử lý interrupt, tự phục hồi và dùng nhiều điều kiện dừng để phân biệt "xong việc" với "thất bại".
- Biết cách coi phân quyền tool là ngữ nghĩa lúc chạy chứ không chỉ đúng/sai, đồng thời quản lý context như một ngân sách bằng CLAUDE.md, MEMORY.md và compact.
- Phân tích được các lỗi như prompt too long, max_output_tokens hay compact thất bại, và thiết kế cách phục hồi ưu tiên chạy tiếp, có circuit breaker để tránh vòng lặp chết.
- Biết cách chia việc cho subagent với trạng thái tách biệt và bước kiểm chứng độc lập, rồi đưa vào nhóm theo lộ trình: ranh giới tối thiểu, định nghĩa kiểm chứng, phê duyệt theo mức rủi ro, và hooks sau cùng.
- Nên biết trước: đã dùng Claude Code hoặc một coding agent tương tự, hiểu cơ bản về LLM, tool calling và context window.
