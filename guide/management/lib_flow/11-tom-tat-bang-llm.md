# 11. Tóm tắt sách bằng LLM

File liên quan:
- `src/code/management/services/summary.py`
- `src/instructions/book_summary.md` (prompt)
- `src/code/utils/llm.py` (dùng lại, không sửa)
- `src/code/utils/runlog.py` (ghi log, dùng lại)
- `data/management/summaries/*.md` (kết quả)

## Lệnh

Chạy ở thư mục READBOOK:

```
.venv\Scripts\python -m app summarize                 # 30 cuốn chưa có summary, gọi claude -p
.venv\Scripts\python -m app summarize --limit 0       # tất cả cuốn còn thiếu
.venv\Scripts\python -m app summarize --model codex   # dùng codex exec thay cho claude
.venv\Scripts\python -m app summarize --api           # gọi API (Gemini, key trong config/env.py)
.venv\Scripts\python -m app summarize --book "Malware Data Science (2018)" --force
.venv\Scripts\python -m app summarize --jobs 3        # 3 cuốn song song
```

| Tuỳ chọn | Model thật trong `llm.py` |
|----------|---------------------------|
| mặc định | `non-claude`: `claude -p --output-format json`, mỗi cuốn một lượt độc lập |
| `--model codex` | `non-codex`: `codex exec --json` |
| `--api` | `gemini`: Gemini API qua `utils/config.loadEnv()` |

Mỗi cuốn mất khoảng 50 giây. Hết quota thì `llm.py` ném `QuotaError`: lệnh dừng, in thông báo, thoát với mã 75. Chạy lại đúng lệnh đó, cuốn đã xong sẽ được bỏ qua.

## Luồng `runSummary()`

1. **Chọn sách:** `pickBooks()` lấy các cuốn chưa có summary và chưa có file `.md`.
   - Cuốn admin đã tự sửa (`meta_by = 'ban'`) hoặc đã duyệt (`reviewed = 1`, dòng `reviewed: yes` trong file) chỉ được chọn khi **còn trống tóm tắt**. Khi đó `keepEdits()` giữ lĩnh vực, cấp độ, tag admin đã đặt; LLM chỉ điền phần trống, file vẫn ghi `by: ban`.
   - Thứ tự xen kẽ giữa các lĩnh vực lớn, để lần chạy thử nhỏ vẫn có đủ loại sách.
2. **Chuẩn bị đầu vào:** `bookInput()` gom các thông tin của cuốn sách:
   - tên, năm, nhãn trong tên file (MEAP, chưa xong…), định dạng và số trang, có phải bản scan không;
   - mục lục đã lưu trong DB (tối đa 90 dòng, cấp 1–2);
   - trích lời nói đầu: `introText()` tìm trang có "Preface / Introduction / Who this book is for…" trong 40 trang đầu;
   - **danh sách 80 đường dẫn lĩnh vực hợp lệ**.
3. **Gọi model:** `makeBackend(model, prompt).send(content)` của READBOOK. Prompt `book_summary.md` có chỗ `{CONTENT}`, và `fillPrompt()` của `llm.py` thay nội dung vào đó.
4. **Kiểm tra:** `checkData()` yêu cầu đủ 3 điều kiện:
   - có "Sách nói về";
   - có ít nhất 2 gạch đầu dòng "học được gì";
   - có ít nhất 1 lĩnh vực đúng danh sách.

   Sai thì hỏi lại một lần, kèm lý do sai.
5. **Ghi file:** `renderMd()` ghi `data/management/summaries/<tên file sách>.md`.
6. **Nhập DB:** `applyData()` gắn lĩnh vực (bỏ qua đường dẫn lạ và báo trong log), tag, summary, learn, cấp độ. Đặt `meta_by = 'claude'` và lưu `meta_hash`.
7. **Log:** mỗi cuốn một dòng trong `logs/slib.log`, qua `RunLog` của READBOOK.

## File `.md` của một cuốn

```markdown
---
stem: AI Agents - The Definitive Guide (2026)
by: claude            # claude = model viết; ban = admin đã sửa trên web
model: non-claude
date: 2026-11-13 20:40
---

# AI Agents - The Definitive Guide (2026)

## Lĩnh vực
- AI Agents/Agent Foundations

## Cấp độ
Trung cấp

## Tag
LLM, ReAct, Supervisor agent

## Sách nói về
...

## Đọc xong, bạn sẽ học được
- Hiểu ...
- Phân biệt được ...
- Nên biết trước: ...
```

**File `.md` là nguồn gốc của nội dung**:
- Lúc start và mỗi lần Rescan, `importAll()` đọc lại mọi file có nội dung thay đổi (so sánh `meta_hash`). Sửa tay file `.md` rồi Rescan là web cập nhật theo.
- Admin sửa trên web (`services/books.update_book`) thì `saveMd()` ghi ngược ra file `.md` với `by: ban`, nên file và DB luôn khớp.
- Folder `data/management/summaries/` **được theo dõi bởi git**: mất DB vẫn còn toàn bộ summary.

## Prompt `src/instructions/book_summary.md`

Prompt viết theo cùng khung với các prompt khác của READBOOK (ROLE / OBJECTIVE / RULES / OUTPUT FORMAT / EXAMPLE).

| Phần | Quy định |
|------|----------|
| Lĩnh vực | Chọn 1–5 đường dẫn, chép nguyên văn từ danh sách, ưu tiên cấp sâu nhất. |
| Cấp độ | Cơ bản / Trung cấp / Chuyên sâu. |
| Tag | 3–8 tag, giữ thuật ngữ tiếng Anh. |
| Sách nói về | 1–2 đoạn, khoảng 60–130 từ. |
| Học được gì | 3–6 gạch đầu dòng, mỗi dòng bắt đầu bằng động từ. Dòng cuối "Nên biết trước:" nếu cần kiến thức nền. |
| Trung thực | Bản scan hoặc ít thông tin thì ghi rõ; bản MEAP thì nói sách chưa xong. |

Muốn đổi giọng văn hay độ dài: sửa prompt, rồi chạy `summarize --force --book "<tên>"` để thử trên một cuốn.

Test: `tests/management/test_summary.py` (thay model thật bằng backend giả).
