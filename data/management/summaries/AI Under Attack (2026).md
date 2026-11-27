---
stem: AI Under Attack (2026)
by: claude
model: non-claude
date: 2026-11-20 10:28
---

# AI Under Attack (2026)

## Lĩnh vực
- AI Security/Security of AI Systems/LLM Security & Privacy
- AI Security/Security of AI Systems/Agentic AI Security
- AI Security/AI Governance & Safety
- Defensive Security/Security Architecture/Secure System Design

## Cấp độ
Trung cấp

## Tag
Prompt injection, Threat modeling, STRIDE, Data poisoning, Model theft, Insecure output handling, Alignment, AI agent

## Sách nói về
Đây là sách thực hành dài 478 trang về các mối đe doạ, cách phòng thủ và quản trị cho hệ thống AI. Mỗi chương có bài lab. Phần 1 giải thích vì sao bảo mật AI khác bảo mật truyền thống: mô hình hoạt động theo xác suất, có hành vi phát sinh, và alignment có thể suy giảm khi fine-tune. Sách dẫn các sự cố thực tế như vụ Replit xoá cơ sở dữ liệu, lỗi RCE trong framework Llama của Meta và trong Vanna.AI, cùng kỹ thuật policy puppetry.

Chương 2 trình bày quy trình 7 bước để mô hình hoá mối đe doạ cho hệ AI (threat modeling), cách tổ chức workshop và case study StyleBot. Chương 3 lập bản đồ bề mặt tấn công gồm prompt, output, bộ nhớ ngữ cảnh, plugin và API. Mục lục chỉ có đến chương 3, nên nội dung về phòng thủ và quản trị ở các phần sau chỉ suy ra từ phụ đề. Tóm tắt dựa trên thông tin chung về sách.

## Đọc xong, bạn sẽ học được
- Hiểu vì sao tính xác suất, hành vi phát sinh và alignment suy giảm khiến hệ AI cần cách làm bảo mật riêng.
- Phân tích được các sự cố thực tế như prompt injection dẫn tới RCE (Vanna.AI, Llama) để rút ra biện pháp kiểm soát.
- Biết cách mô hình hoá mối đe doạ theo 7 bước: vẽ data-flow diagram, áp STRIDE kèm các mối đe doạ riêng của AI, chấm điểm rủi ro, chọn biện pháp kiểm soát và ghi lại rủi ro còn lại.
- Biết cách tổ chức một workshop threat modeling hai giờ và chọn giữa công cụ thủ công với nền tảng tự động.
- Lập được bản đồ bề mặt tấn công của ứng dụng AI qua prompt, output, bộ nhớ ngữ cảnh, plugin và API.
- Nên biết trước: kiến thức bảo mật ứng dụng cơ bản và cách một ứng dụng LLM vận hành.
