# Bước 5: Bước 3 của pipeline, dịch có lưu tiến độ

> Đã đổi ở [bước 10](10_optimize.md): bỏ lưu tiến độ theo phiên; lỗi hoặc hết quota thì lần sau dịch lại cả chương. Prompt gửi kèm phiên 1.

File: `translate/core/en2vi.py` (gọi model qua `utils/llm.py`).

## Lưu tiến độ

```
tran/Sách_03_vi.md.part         các phiên đã dịch (nối tiếp, giống appendMd cũ)
tran/Sách_03_vi.md.state.json   {model, limit, total, done, text_hash, sess_id, updated}
```

- Sau mỗi phiên: nối bản dịch vào `.part`, ghi lại file state.
- Xong mọi phiên: đổi tên `.part` thành `_vi.md`, xóa file state. **`_vi.md` chỉ xuất hiện khi chương đã dịch đủ**, nhờ vậy lỗi 2 không còn.
- `pickStart` quyết định bắt đầu từ đâu:
  - Không có gì: `dịch mới`.
  - Có `.part` và state khớp: `dịch tiếp từ k/n`.
  - Mã băm text khác: `dịch lại từ đầu (text đã đổi)`.
  - `limit` hoặc số phiên khác: `dịch lại từ đầu (giới hạn ký tự đã đổi)`.
  - Thiếu một trong hai file: `dịch lại từ đầu (thiếu file tiến độ)`.

## Hội thoại

- **Codex/Claude stateful:** khi dịch tiếp mà state có `sess_id` cùng model, gọi `backend.attach(sess_id)` (`codex exec resume` / `claude --resume`). Nếu lần gửi đầu báo lỗi (không phải quota), mở hội thoại mới, gửi lại prompt hướng dẫn, rồi dịch tiếp phiên đó.
- **Gemini:** luôn mở chat mới. Giữ cách cũ: mở chat mới sau mỗi `--max-requests` lần gửi.
- **Stateless** (`non-codex`, `non-claude`): mỗi phiên gửi prompt + nội dung. Giới hạn phiên được trừ đi độ dài prompt (`sessLimit`, giống bản cũ).
- CLI chạy trong `%TEMP%\readbook_llm`, không phải trong project.

## Hết quota và lỗi

- `QuotaError` chứa dòng thông báo gốc. `transBook` dừng dịch ngay; các chương sau được ghi `chưa dịch (hết quota)`, hoặc `đã có` nếu đã dịch từ trước.
- Lỗi khác chỉ làm lỗi chương đó; log ghi `… → dừng k/n, lỗi: <dòng lỗi cuối>`. Có `-v` thì in thêm chi tiết lỗi.
- Tỉ lệ VI/EN dưới 0.7 thì ghi `⚠ thiếu?`.

## Test (`tests/test_en2vi.py`, model giả)

- Hết quota ở phiên 2/3 → `.part` có phiên 1, state `done=1`; chạy lại → `dịch tiếp từ 2/3`, nối lại `s1`, file cuối đủ 3 phiên theo đúng thứ tự, file phụ bị xóa.
- Text bị sửa giữa chừng → dịch lại từ đầu.
- Nối hội thoại thất bại → mở hội thoại mới và dịch tiếp.
- Cả sách: hết quota ở chương 02 → 01 xong, 02 dừng, 03 (đã có) bỏ qua; `--overwrite` dịch lại chương đã có.
