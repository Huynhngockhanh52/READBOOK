---
stem: MCP Engineering Handbook (2026)
by: claude
model: non-claude
date: 2026-11-20 10:42
---

# MCP Engineering Handbook (2026)

## Lĩnh vực
- AI Agents/Agent Protocols & Tools
- Large Language Models/LLM Application Development
- Large Language Models/Context Engineering

## Cấp độ
Trung cấp

## Tag
MCP, Tool calling, JSON Schema, Structured output, Streamable HTTP, stdio, JSON-RPC, Context rot

## Sách nói về
Cẩm nang thực hành cho kỹ sư phần mềm muốn xây tích hợp AI thực tế bằng Model Context Protocol (MCP). Sách mở đầu bằng bài toán ngữ cảnh khi AI chuyển từ chatbot sang agent. Tiếp theo là kiến trúc host–client–server, ba tác nhân model–ứng dụng–người dùng và hai tầng data và transport. Chương 1 kết thúc bằng việc dựng kết nối MCP đầu tiên và nối model vào giao thức.

Chương 2 bàn về tool: schema, output có cấu trúc, context rot, tác vụ chạy lâu và cách xử lý khi có quá nhiều tool. Chương 3 bàn về resource: template, subscription, caching và chiến lược giữ dữ liệu luôn mới. Chương 4 trình bày transport stdio và Streamable HTTP, lõi giao thức stateless, giao tiếp từ server về client và versioning. Mục lục được cung cấp chỉ đến chương 4; các chương sau chưa được mô tả ở đây.

## Đọc xong, bạn sẽ học được
- Hiểu kiến trúc MCP: vai trò của host, client và server, cách tách tầng data với tầng transport, và cách khai báo capability.
- Biết cách thiết kế tool cho model: viết input/output schema, đặt tên và tiền tố, quản lý ID trong ngữ cảnh, xử lý tác vụ chạy lâu và hạn chế context rot.
- Biết cách xử lý server có quá nhiều tool bằng dynamic tools hoặc mega-tool, và đánh giá chất lượng tool.
- Biết chọn một trong ba cách đưa resource vào ngữ cảnh: do người dùng, do ứng dụng, hoặc do model qua tool wrapper. Biết dùng resource template, subscription và caching với `ttlMs`/`cacheScope`.
- Biết chọn giữa stdio và Streamable HTTP, giữ trạng thái không cần session bằng explicit handle pattern, và xử lý versioning cùng tương thích ngược.
- Nên biết trước: kinh nghiệm lập trình backend, hiểu HTTP và JSON, và đã từng gọi API của một LLM.
