---
stem: AI Agents for Offensive Security (2026) (chưa xong)
by: claude
model: non-claude
date: 2026-11-13 20:52
---

# AI Agents for Offensive Security (2026) (chưa xong)

## Lĩnh vực
- AI Security/AI for Cybersecurity/Offensive AI
- AI Agents/Agent Foundations
- AI Agents/Multi-Agent Systems
- Offensive Security/Penetration Testing

## Cấp độ
Trung cấp

## Tag
LLM, Threat modeling, Agent orchestration, Passive reconnaissance, Artifact provenance, Safety gates, Triage agent

## Sách nói về
Đây là bản đọc sớm (MEAP), sách chưa hoàn chỉnh và hiện mới có 4 chương. Sách viết cho người làm pentest, bug bounty và red team. Tác giả cho rằng cái khó không nằm ở công cụ mà ở việc diễn giải khối dữ liệu recon và scan ngày càng lớn. Vì vậy AI chỉ được coi là một thành phần trong pipeline, còn quyết định vẫn do con người đưa ra.

Chương 1 mô hình hoá mối đe doạ cho pipeline agent và nói về vai trò của LLM và artifact trong việc ra quyết định khi tấn công. Chương 2 xây một agent tối giản có cơ chế an toàn, rồi xây một triage agent. Chương 3 mở rộng sang hệ nhiều agent, gồm: dùng artifact làm giao diện giữa các agent, provenance và replay, điều phối, safety gate, xử lý lỗi và các kiểu thất bại thường gặp. Chương 4 xây một pipeline trinh sát thụ động.

## Đọc xong, bạn sẽ học được
- Hiểu vì sao tự động hoá bằng script là không đủ, và biết cách mô hình hoá mối đe doạ khi đưa bước suy luận của LLM vào pipeline tấn công.
- Tự xây được một agent tối giản và một triage agent để lọc và xếp ưu tiên kết quả quét.
- Biết cách thiết kế hệ nhiều agent dùng artifact làm giao diện, có lưu nguồn gốc dữ liệu (provenance), chạy lại được (replay) và kiểm tra lại được (audit).
- Biết đặt safety gate, kiểm soát quyền và ranh giới bộ nhớ để agent không vượt phạm vi được phép, và nhận ra các kiểu thất bại của hệ nhiều agent.
- Tự dựng được một pipeline trinh sát thụ động, rồi biết cách kiểm tra và đọc kết quả của nó.
- Nên biết trước: nền tảng offensive security (pentest, bug bounty hoặc red team), quen dùng dòng lệnh và đọc kết quả scan. Không cần nhiều kinh nghiệm về AI. Bản MEAP mới dừng ở phần trinh sát.
