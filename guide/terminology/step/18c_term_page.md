# 18c — Trang học đầy đủ (Terminology giai đoạn C) và đường dẫn cho mọi trang

Thiết kế gốc: `18_app_terminology.md` (giai đoạn C). Bản mẫu đã duyệt: `.superpowers/brainstorm/88-1795710751/content/terminology-preview-20.html` (trang "Attention mechanism").

## Yêu cầu (lời anh/chị)

- "bạn viết các chức năng không theo dạng đường dẫn lớn à, tôi thấy chỉ sử dụng 127.0.0.1:8765"
- "trang học không giống như bạn demo… không có minh họa theo dạng gif… nội dung không đẹp lắm, cách trình bày không đẹp lắm"
- "cần viết một prompt để theo đúng cấu trúc, đúng các mục, sau đó gọi để claude hoặc codex làm như việc dịch chỉ khác prompt gửi đi thôi"
- Đã chốt: làm đường dẫn → trang học mới theo bản mẫu → chạy thử 3 thuật ngữ cho anh/chị xem → duyệt rồi mới chạy phần còn lại.

## 1. Đường dẫn (đã thu gọn theo yêu cầu: "phân chia đường dẫn ít thôi")

Chỉ hai cấp `/<khu>/<trang>`: `/library`, `/library/road`, `/management/{overview,books,fields,toc,paths}`, `/translate/{books,read,process}`, `/slide/{books,view,process}`, `/pipeline/run`, `/terminology/{notes,terms,study,map,process}`, `/account/{classes,grants}`, và `…/monitor`. Không đưa sách / chương / thuật ngữ vào địa chỉ: trang tự nhớ mục đang mở như trước. Cửa sổ sách giữ link cũ `#sach-<id>`.

- `shell/url.js` (hàm thuần, có test), `shell/app.js` (`syncUrl`, đọc địa chỉ lúc mở và khi Back / Forward), `app/api/pages.py` (máy chủ trả `index.html` cho các đường dẫn trang).

## 2. Prompt và cách gọi model (như bước dịch)

- `src/instructions/term_page.md`: vai trò, quy tắc, **đúng cấu trúc file trả về** (các mục cố định, khối `diagram` JSON theo 7 kiểu). `term_page_next.md`: mẫu cho thuật ngữ tiếp theo trong cùng hội thoại.
- Model chọn được: `claude`, `codex` (giữ hội thoại: prompt gửi một lần, các thuật ngữ sau chỉ gửi mẫu ngắn) hoặc `non-claude` / `non-codex` (mỗi thuật ngữ một hội thoại). Mỗi hội thoại tối đa 6 thuật ngữ rồi mở hội thoại mới (giữ ngữ cảnh gọn).
- Đầu vào mỗi thuật ngữ: tên, tên khác, mục cha, định nghĩa trong sổ tay, đoạn trích ở trang sách, **danh sách hình ứng viên** (nhãn + chú thích tiếng Anh, cùng trang hoặc cùng chương), thuật ngữ liên quan.
- Đầu ra (Markdown), app kiểm trước khi ghi; sai thì hỏi lại một lần, vẫn sai thì báo lỗi thuật ngữ đó:

```
---
vi: <tên tiếng Việt>
category: <cụm, 2–4 từ>
minutes: <số phút đọc>
---
## Định nghĩa
## Sơ đồ            (đúng một khối ```diagram```)
## Giải thích
## Ví dụ minh hoạ    (chữ / code; được thêm một khối ```diagram``` kiểu bars, compare hoặc matrix)
## Hình trong sách   ("- <nhãn hình> | <chú thích tiếng Việt>", chỉ chọn trong danh sách ứng viên; không có thì "- không có")
## Lưu ý
## Tự kiểm tra       ("1. câu hỏi" + "   > đáp án", 3–5 câu)
## Liên quan         (chỉ chọn trong danh sách ứng viên)
```

- App tự viết "Đọc trong sách" (từ Index) và giữ "Ghi chú của tôi" (anh/chị viết, `by: ban`, AI không bao giờ ghi đè).
- Chạy qua hàng đợi chung: lượt `kind: "term"`, `steps: "4"`, `keys` = key thuật ngữ, `model`, `options` (`books`, `random`, `seed`, `top`, `field`, `scope_name`). Lệnh `terminology/run.py -s 4 … --model claude`.

## 3. Sơ đồ động (7 kiểu)

Khối `diagram` là JSON: `{"kind", "title", ...dữ liệu theo kiểu, "steps": [{"say": "câu tiếng Việt", "show": [id…], "focus": id?}]}`. Mỗi bước hiện thêm các phần trong `show` (cộng dồn) và tô `focus`.

| kind | Dữ liệu |
|---|---|
| `flow` (luồng từng bước) | `nodes: [{id, label, note?}]`, `edges: [[from, to, label?]]` |
| `layers` (các lớp xếp chồng) | `layers: [{id, label, note?}]` (dưới lên trên) |
| `compare` (so sánh A/B) | `a: {title, items: [{id, text}]}`, `b: {title, items: [...]}` |
| `bars` (trọng số / cột) | `items: [{id, label, value}]`, `unit?` |
| `matrix` (ma trận) | `rows: [label]`, `cols: [label]`, `cells: [[text]]`, id ô = `r<i>c<j>` |
| `timeline` (dòng thời gian) | `events: [{id, when, label, note?}]` |
| `tree` (cây khái niệm) | `root: {id, label, children: [...]}` |

- Bộ vẽ ở `js/terminology/diagram/` (mỗi kiểu một file + `player.js` chạy / dừng / bước + `gif.js`). SVG tự vẽ, không thư viện ngoài.
- **Lưu GIF:** vẽ từng bước ra canvas rồi mã hoá GIF ngay trên trình duyệt (bộ mã hoá LZW tự viết), tải file về.
- Kiểm JSON ở máy chủ (`terminology/diagram.py`, hàm thuần có test) trước khi ghi file.

## 4. Hình trong sách

- Bước 1 đã có danh sách hình (nhãn, trang, chú thích) của 16 cuốn. Máy chủ cắt hình từ trang PDF (ảnh lớn nhất nằm trên chú thích, không có thì cắt vùng phía trên chú thích), lưu `data/terminology/figures/<stem>/<nhãn>.png`, phục vụ qua `GET /api/terms/figure`.
- Không AI; AI chỉ chọn hình nào hợp và dịch chú thích.

## 5. Trang học (theo bản mẫu)

- Đầu trang: tên, tên tiếng Việt, chip (phút đọc, số cuốn, trạng thái học, cụm).
- Trục "đốt tre" bên trái đánh số từng thẻ, lấp dần khi cuộn.
- Mỗi thẻ có biểu tượng, tiêu đề và nhãn nguồn ("AI · từ N đoạn trích", "lấy thẳng từ trang sách · không AI", "đã sửa tay").
- Thẻ: Định nghĩa · Sơ đồ động · Giải thích · Ví dụ minh hoạ · Hình trong sách · Tự kiểm tra (thẻ lật) · Liên quan · Đọc trong sách (bìa, chương, trang, nút Mở trang) · Ghi chú của tôi.
- Cuối trang: Đã hiểu / Học sau (lưu `learn:` trong file thuật ngữ), Tiếp theo.
- Khung phải: Mục lục (đánh dấu thẻ đang đọc) | Tuỳ biến thẻ (bật/tắt, kéo đổi thứ tự, mẫu Đầy đủ / Ngắn / Ôn tập; nhớ trên trình duyệt).
- Danh sách trái: phạm vi, tìm, trạng thái học.

## Không làm (đợt này)

- Bước 3 (gom cụm, tầng) và trang Lộ trình học.
- Bôi đen ở thẻ Đọc của Translate để thêm vào sổ; "Đọc bản dịch".

## Kiểm thử

- pytest: kiểm khối diagram (7 kiểu, id lạ, bước rỗng), đọc file trả về (thiếu mục, thứ tự sai, hình ngoài danh sách), gọi model giả theo hội thoại, cắt hình, API trang học và ghi chú (không ghi đè mục AI).
- `node --test`: `url.js` (đi và về cho mọi khu), bố cục từng kiểu sơ đồ, bộ mã hoá GIF (giải mã lại khớp điểm ảnh).
- Trình duyệt: mọi đường dẫn mở đúng trang, Back/Forward, trang học đủ thẻ, sơ đồ chạy, Lưu GIF tải được file.
