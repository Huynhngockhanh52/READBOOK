---
stem: Practical MCP Security (2026)
by: claude
model: non-claude
date: 2026-11-20 10:45
---

# Practical MCP Security (2026)

## Lĩnh vực
- AI Security/Security of AI Systems/Agentic AI Security
- AI Agents/Agent Protocols & Tools
- Defensive Security/Identity, Authentication & Biometrics
- Application & Cloud Security/Secure Coding

## Cấp độ
Trung cấp

## Tag
MCP, OAuth 2.1, PKCE, Prompt injection, Tool poisoning, OWASP, CVE, Python

## Sách nói về
Đây là cẩm nang thực hành về bảo mật Model Context Protocol (MCP), chuẩn mở để kết nối AI agent với công cụ và dữ liệu. Sách mở đầu bằng kiến trúc host–client–server, luồng discovery và gọi tool, điểm quyết định và điểm thực thi chính sách (PDP/PEP). Tiếp đó sách so sánh hai transport stdio và Streamable HTTP, rồi dựng mô hình mối đe doạ nhìn từ hai phía và đối chiếu với OWASP Top 10 cho agentic AI và cho API.

Ba chương tiếp theo bàn về xác thực và ủy quyền: OAuth 2.1, PKCE, Dynamic Client Registration, scope, Resource Indicators, refresh token và tích hợp IdP. Phần sau phân tích các kiểu tấn công riêng của MCP như rug pull, line jumping và tool poisoning. Sách cũng mổ xẻ các CVE thực tế trong MCP Inspector và mcp-remote, rồi chuyển sang bảo mật server chạy cục bộ. Nhiều chương có code Python minh hoạ và checklist kiểm soát. Mục lục được cung cấp chỉ đến chương 9.

## Đọc xong, bạn sẽ học được
- Hiểu kiến trúc host–client–server của MCP, vai trò của PDP/PEP và khác biệt về bảo mật giữa stdio và Streamable HTTP.
- Biết cách triển khai ủy quyền OAuth 2.1 cho MCP server với PKCE, Dynamic Client Registration (RFC 7591), scope tối thiểu và Resource Indicators (RFC 8707), có tích hợp Auth0, Stytch hoặc Entra ID.
- Nhận diện và chặn được prompt injection gián tiếp, rug pull, line jumping và tool poisoning bằng ngữ cảnh có cấu trúc và chính sách do host nắm giữ.
- Phân tích các CVE MCP năm 2025 (vượt ranh giới thư mục qua symlink, RCE, command injection) và viết code Python chạy tiến trình an toàn, không qua shell.
- Biết cách giữ secret ngoài file cấu hình, quản lý biến môi trường và gia cố MCP server chạy cục bộ qua stdio.
- Nên biết trước: lập trình Python, HTTP/REST API, khái niệm OAuth cơ bản và đã từng dùng LLM hoặc AI agent.
