---
stem: Harness Engineering for Language Agents (2026)_paper
by: claude
model: non-claude
date: 2026-11-14 00:27
---

# Harness Engineering for Language Agents (2026)_paper

## Lĩnh vực
- AI Agents/AI-Assisted Software Engineering/Harness Engineering
- AI Agents/Agent Evaluation & Observability

## Cấp độ
Chuyên sâu

## Tag
LLM agent, CAR (control–agency–runtime), HarnessCard, Tool use, Scaffolding, Context engineering, Prompt engineering, Benchmark

## Sách nói về
Đây không phải sách mà là một bài báo nghiên cứu dài 25 trang, đăng dạng preprint trên Preprints.org và chưa qua bình duyệt. Bài lập luận rằng độ tin cậy của language agent không chỉ do mô hình nền hay prompt quyết định. Đó là những agent làm việc qua tool, file, trình duyệt, API và phiên làm việc kéo dài. Độ tin cậy của chúng phụ thuộc vào harness layer bên ngoài mô hình. Lớp này quyết định chỉ dẫn nào còn hiệu lực, agent được làm gì, trạng thái được lưu ra sao và lỗi được xử lý thế nào.

Tác giả chia harness thành ba phần: control, agency và runtime (CAR). Bài đặt harness engineering nối tiếp prompt engineering và context engineering, rồi rà soát 63 công trình liên quan. Kết quả cho thấy nhiều thực hành về harness chỉ được ghi trong ghi chú kỹ thuật công khai, ít xuất hiện trong bài báo học thuật. Bài cũng cho rằng một phần kết quả tốt của agent có thể đến từ harness chứ không chỉ từ mô hình, và đề xuất HarnessCard để ghi lại cấu hình harness khi công bố kết quả.

## Đọc xong, bạn sẽ học được
- Hiểu harness layer là gì và vì sao nó quyết định độ tin cậy của language agent khi agent thực hiện nhiều bước liên tiếp.
- Biết cách dùng khung CAR để phân tích một agent harness: chỉ dẫn nào ràng buộc agent, hành động nào được phép, trạng thái và lỗi được quản lý ra sao.
- Phân biệt được harness engineering với prompt engineering và context engineering.
- Nhận ra khi nào kết quả benchmark của agent có thể phụ thuộc vào harness, để đọc các bảng so sánh mô hình một cách thận trọng hơn.
- Biết cách dùng HarnessCard để ghi lại cấu hình harness khi báo cáo thí nghiệm với agent.
- Nên biết trước: khái niệm LLM agent, tool use, prompt và context engineering. Bài chưa qua bình duyệt, nên đọc như một khung đề xuất, chưa phải chuẩn đã được kiểm chứng.
