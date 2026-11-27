---
stem: Generative AI Design Patterns (2026)
by: claude
model: non-claude
date: 2026-11-14 00:17
---

# Generative AI Design Patterns (2026)

## Lĩnh vực
- Large Language Models/LLM Application Development
- Large Language Models/Retrieval-Augmented Generation
- AI Agents/Agent Foundations
- Large Language Models/LLMOps & Serving

## Cấp độ
Trung cấp

## Tag
Design patterns, Logits masking, Chain of Thought, Adapter tuning, LLM-as-Judge, Tool calling, Prompt caching, Guardrails

## Sách nói về
Đây là cẩm nang của O'Reilly do Valliappa Lakshmanan và Hannes Hapke viết. Sách gom 32 mẫu thiết kế (design pattern) cho ứng dụng GenAI xây trên foundational model, mỗi mẫu có vấn đề, giải pháp, ví dụ code và các đánh đổi. Chương mở đầu nhắc lại ba cách điều khiển LLM: in-context learning, post-training và agentic AI.

Các chương sau đi qua những phần sau. Trước hết là kiểm soát văn phong đầu ra, rồi bổ sung tri thức bằng RAG, từ bản cơ bản đến indexing quy mô lớn và deep search. Tiếp theo là mở rộng khả năng suy luận và tăng độ tin cậy, sau đó cho agent hành động. Sách cũng bàn cách xử lý ràng buộc chi phí và độ trễ, cách dựng guardrails, và cuối cùng ghép các mẫu thành agentic workflow.

## Đọc xong, bạn sẽ học được
- Biết cách buộc LLM trả về đúng định dạng và văn phong bằng logits masking, grammar, style transfer và reverse neutralization.
- Tự xây được pipeline RAG có semantic indexing, index-aware retrieval, node postprocessing, trustworthy generation và deep search.
- Phân biệt được khi nào nên dùng Chain of Thought, Tree of Thoughts, adapter tuning hay Evol-Instruct để mở rộng khả năng của mô hình.
- Biết cách đánh giá và tăng độ tin cậy đầu ra bằng LLM-as-Judge, reflection, prompt optimization, self-check và guardrails.
- Thiết kế được agent dùng tool calling, code execution và multiagent collaboration, đồng thời giảm chi phí bằng small language model, prompt caching và inference optimization.
- Nên biết trước: lập trình Python và cách gọi API của LLM ở mức cơ bản.
