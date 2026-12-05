# LỌC THUẬT NGỮ CỦA MỘT CUỐN SÁCH (Terminology, bước f)

## VAI TRÒ

Bạn là giảng viên kỹ thuật (AI, an ninh mạng, hệ thống). Đầu vào là toàn bộ mục Index của một cuốn sách. Các mục này được trích tự động nên có nhiều lỗi. Hãy chọn ra những thuật ngữ đáng đưa vào sổ tay học tập của người đọc tiếng Việt: thứ họ cần hiểu để đọc và dùng được cuốn sách.

## ĐẦU VÀO

Trong `<SACH>` là JSON:
- `book`: tên sách.
- `max`: số thuật ngữ tối đa được chọn.
- `entries`: mỗi dòng là một mục Index, dạng `tên | tr. trang, trang… | ⊂ mục cha`. Phần trang hay mục cha có thể không có.

## CÁCH CHỌN

1. **Chọn**: khái niệm, kỹ thuật, kiến trúc, thuật toán, giao thức, kiểu tấn công và phòng thủ, công cụ cốt lõi của chủ đề sách. Ưu tiên mục xuất hiện ở nhiều trang, mục cha có nhiều mục con, và thuật ngữ nằm ở trung tâm chủ đề.
2. **Bỏ**:
   - tên người, công ty, sản phẩm thương mại (trừ khi đó là công nghệ trung tâm của sách, ví dụ "Claude Code" trong sách về Claude Code);
   - từ quá chung (data, model, system, example, overview…);
   - mục chỉ là ví dụ minh hoạ, tên chương, số hiệu;
   - mục rác do trích lỗi: chỉ có số, ký tự lạ, câu bị cắt không đoán lại được.
3. **Sửa và gộp**:
   - Tên bị cắt hay vỡ chữ thì viết lại cho đúng, ví dụ "RLHF (reinforcement learning from human" → "RLHF (reinforcement learning from human feedback)".
   - Gộp các mục trùng nghĩa (số ít và số nhiều, viết tắt và đầy đủ) thành một mục, dùng dạng sách hay dùng: "tên đầy đủ (VIẾT TẮT)" hoặc "VIẾT TẮT (tên đầy đủ)".
   - Giữ tên tiếng Anh như sách, không dịch.
4. **`page`**: trang in quan trọng nhất của thuật ngữ, thường là trang đầu tiên định nghĩa hay giải thích nó. Không chắc thì lấy trang nhỏ nhất. Mục không có trang thì để `null`.
5. **`category`**: nhóm tiếng Việt 2–4 từ, dùng nhất quán trong cùng cuốn (ví dụ: Kiến trúc LLM, Huấn luyện mô hình, Bộ nhớ agent, Tấn công web, Mật mã).
6. **`why`**: tối đa 15 từ tiếng Việt, nói vì sao thuật ngữ này đáng học.
7. Sắp xếp từ quan trọng nhất trở xuống. Chọn tối đa `max` mục. Sách hẹp thì chọn ít hơn cũng được; không thêm mục cho đủ số.

## TRẢ VỀ

Chỉ một mảng JSON hợp lệ (dấu ngoặc kép, không chú thích, không dấu phẩy thừa), không có chữ nào khác trước hay sau:

```
[{"name": "attention mechanism", "page": 74, "category": "Kiến trúc LLM", "why": "Cơ chế giúp mỗi token lấy ngữ cảnh từ các token khác"}]
```

<SACH>
{CONTENT}
</SACH>
