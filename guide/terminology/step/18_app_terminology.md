# 18. Chức năng Terminology: sổ tay, thuật ngữ, bản đồ và trang học

Bản xem trước đã duyệt từng phần: `.superpowers/brainstorm/88-1795710751/content/terminology-preview-20.html` (dữ liệu mẫu).

## Yêu cầu (lời anh/chị)

- "input là một cuốn sách và sẽ tạo ra các thuật ngữ để sau này muốn học hoặc tra cứu thì nó sẽ biết có trong cuốn nào … một nhóm kỹ thuật … nhiều cuốn đề cập, tôi sẽ mở ra để đọc"
- "không cần dịch mà vẫn có các thuật ngữ … sau này dịch … gom lại, tạo thành một roadmap lớn"
- "mỗi terminology sẽ có một trang để xem … định nghĩa, ví dụ minh họa, tham khảo, giống như viết blog"; "Làm thêm hình minh họa hoặc một cái gif"
- "tôi muốn sau sẽ đọc trong sách nữa"
- "Xây dựng một map … giống như một graph"; "chưa thấy được tầng cấu trúc" → ba cách xem.
- "khi tôi đọc sách thì sẽ có một số định nghĩa, hoặc cụm từ không hiểu, tôi sẽ thêm vào đó"
- "mỗi thuật ngữ tạo một mã băm … lowercase hết … bỏ hết dấu cách rồi băm làm key"
- "không lưu definition trong db … mỗi terminology sẽ lưu vào file markdown, sẽ nhờ từng claude hoặc codex tự làm, tương tự như dịch sách"
- "Definition vẫn viết nhưng bạn dùng nó làm định nghĩa luôn trong md … cho phép chỉnh sửa để câu mạch lạc hơn"
- "Không cần đường dẫn đến file md … sử dụng key làm tên file"
- "không có index thì thôi, tự thủ công hoặc tôi sẽ copy cho bạn, bỏ cái toc đi"; status "HIEU, CHUA, NON"
- "bây giờ xây quy trình đi, để tôi thử nghiệm với các cuốn sách trong AI agents"

## Mục đích

Học và tra cứu kiến thức xuyên suốt thư viện mà **không phải dịch trước**.

Thuật ngữ đến từ hai nguồn:
- mục **Index** của sách;
- **sổ tay** anh/chị ghi trong lúc đọc.

AI chỉ làm phần sách không có: gom nhóm, và viết **file thuật ngữ** (định nghĩa, giải thích, ví dụ, sơ đồ, câu hỏi). Kết quả là khung cho một lộ trình lớn. Về sau, cuốn nào được dịch thì nối thêm bản dịch.

## Cách làm đã chọn

**Index + sổ tay, không dùng AI**, để lấy thuật ngữ và vị trí. **AI dùng theo từng thuật ngữ**, giống dịch từng chương.

Đã bỏ hai cách:
- AI đọc nguyên cuốn: tốn, mất độ chính xác tới trang.
- Embedding / vector: nặng, cần thêm thư viện.

Đã khảo sát (chỉ đọc):
- 287/365 cuốn có Index trong bookmark.
- 246/320 PDF có page label.
- Khoảng 2/3 PDF có chú thích "Figure N-M".
- Index có ba kiểu:
  - O'Reilly `term, 43-46`;
  - Manning: em-space trước số trang;
  - Packt: hai dấu cách, mục chính in đậm.

  Cả ba phân cấp bằng thụt lề.
- EPUB O'Reilly: Index là các liên kết tới tên mục.

## Khái niệm

- **Key** của một thuật ngữ = 10 ký tự hex đầu của `sha1(chuẩn hoá(tên))`. Chuẩn hoá: Unicode NFC, chữ thường, bỏ mọi khoảng trắng và dấu `-`.
  - Cùng chữ thì cùng key, dù chữ đó đến từ sổ tay hay Index, ở cuốn nào cũng vậy.
  - `name` là chữ hiển thị.
- **Thuật ngữ cha (`parent`):** mục con trong Index thụt vào dưới một mục chính. Ví dụ `memory, 88` nằm dưới `agents`, nên lần xuất hiện đó có `parent = agents`. Dùng cho quan hệ `sub` và Cây phân tầng.
- **Phạm vi:** một lĩnh vực của thư viện cùng mọi nhánh con. Cuốn thuộc phạm vi nếu có ít nhất một lĩnh vực nằm dưới đó.

## File (nguồn của nội dung) — tất cả trong `data/terminology/`, git bỏ qua

### Sổ tay `notes/<stem>.md` (anh/chị ghi; stem = tên file sách bỏ đuôi, ví dụ `notes/Hands-On Large Language Models (2024).md`)

```markdown
---
book_id: Hands-On Large Language Models (2024)
---
## Ch.3 · Looking Inside Large Language Models

### attention mechanism
- key: a3f9c1e2b7
- page: 74
- category: Kiến trúc Transformer
- status: NON
- definition: Cơ chế để mô hình nhìn sang các từ khác trong câu rồi quyết định dựa vào từ nào nhiều hơn.
```

Cấu trúc:
- `book_id` là stem của sách. `## …` là chương, app tạo sẵn khung chương từ mục lục. `### …` là `name`.

Các trường:
- `key`: app điền vào chỗ đang trống, và chỉ thêm `key`, không đụng phần khác của file. Đổi tên thì xoá giá trị `key`, app tạo mã mới; nút **Đổi tên** trong app làm việc này và đổi tên luôn file thuật ngữ.
- `page`: trang **in** trong sách. App đổi ra trang PDF khi mở sách.
- `category`: AI điền từ danh sách cụm của phạm vi (bước 3) nếu đang trống. Anh/chị sửa thì AI không ghi đè.
- `status`: `NON` (chưa xem; mặc định khi trống), `CHUA` (chưa hiểu, đang học), `HIEU` (đã hiểu). Không phân biệt hoa thường.
- `definition`: định nghĩa của anh/chị. Đây **không** phải trạng thái.

Một `key` xuất hiện hai lần trong cùng một sổ: dùng lần đầu, báo trong log.

### Index dán tay `index/<stem>.txt`

Cuốn không có Index trong bookmark: anh/chị dán chữ của mục Index vào file này, bước 1 đọc bằng cùng bộ đọc. Không có cả hai thì cuốn đó chỉ có sổ tay. **Không lấy từ mục lục.**

### Kết quả trích `index/<stem>.json`

- Gồm `version`, `src_mtime`, các mục `{name, page_pdf, page_label, chapter, parent, see[]}` và danh sách hình `{label, page_pdf, caption}`.
- Xoá đi thì chạy lại được.

### File thuật ngữ `terms/<key>.md`

Tên file là key, nên không lưu đường dẫn ở đâu cả.

```markdown
---
key: a3f9c1e2b7
name: attention mechanism
category: Kiến trúc Transformer
scope: AI Agents
by: {definition: ban, explain: claude}      # thẻ nào anh/chị đã sửa thì 'ban', AI không ghi đè
---
## Định nghĩa
## Giải thích
## Ví dụ minh hoạ
## Sơ đồ          (khối ```diagram``` chứa JSON; app vẽ thành sơ đồ động)
## Lưu ý
## Tự kiểm tra
## Liên quan
## Đọc trong sách
```

Mục **Định nghĩa**:
- Lấy `definition` trong sổ tay. AI được **sửa câu cho mạch lạc, giữ nguyên ý**, ghi `(AI chỉnh câu)`. Sổ trống thì AI viết, ghi `(AI viết)`.
- Anh/chị sửa `definition` trong sổ thì lần chạy sau AI làm lại mục này, trừ khi mục này trong file đã là `ban`.

### Các file khác

- `scopes/<field-slug>.json`: danh sách cụm của một phạm vi (tên Anh/Việt, thứ tự, `by`), cùng `category` và tầng (1 Cơ bản, 2 Cốt lõi, 3 Nâng cao) của từng key.
- `merges.json`: lưu các lần anh/chị bấm Gộp / Bỏ gộp trên app, vì DB được dựng lại từ file.
  - `merge` là `{bí danh: key đích}`, ví dụ `rag` → `retrievalaugmentedgeneration`;
  - `split` là danh sách cặp key không được tự gộp.
- `figures/<stem>/<label>.png`: hình cắt khi cần.
- `logs/changes-YYYY-MM.log`: **nhật ký thay đổi** ("cần một file log để xem trường nào bị xóa hoặc như nào"). Mỗi dòng một thay đổi, chỉ ghi thêm, mỗi tháng một file:
  ```
  2026-11-27 21:04:12  notes  Hands-On LLM (2024)  Ch.3  attention mechanism [a3f9c1e2b7]  status: NON → CHUA
  2026-11-27 21:05:40  notes  Hands-On LLM (2024)  Ch.3  self-attention [5be01c77d2]  XOÁ MỤC (definition cũ: "…")
  2026-11-27 21:06:02  notes  Hands-On LLM (2024)  Ch.4  zero-shot classification [9c2e…]  THÊM MỤC
  2026-11-27 21:07:15  notes  Hands-On LLM (2024)  Ch.3  attention [77aa…] → attention mechanism [a3f9…]  ĐỔI TÊN
  2026-11-27 21:10:00  merge  rag → retrievalaugmentedgeneration  GỘP
  2026-11-27 22:31:09  ai     terms/a3f9c1e2b7.md  VIẾT (claude)  ·  mục Định nghĩa: (AI chỉnh câu)
  2026-11-27 22:40:55  index  AI Agents in Action (2026)  TRÍCH 1.204 mục (trước: 1.198)  +9 / -3
  ```
  - Ghi lại: mục thêm / xoá / đổi tên, từng trường đổi (giá trị cũ → mới; với giá trị xoá thì ghi cả nội dung cũ, để khôi phục được), gộp / bỏ gộp, AI viết hoặc viết lại file thuật ngữ, số mục trích thay đổi.
  - Sửa sổ tay bằng trình soạn thảo bên ngoài: lần đồng bộ sau so file mới với bản đã biết (lưu trong DB), rồi ghi các khác biệt.
  - Thẻ Xử lý có ô **Nhật ký** để xem và lọc theo sách / thuật ngữ.
- Mọi lần ghi file: ghi ra file tạm rồi đổi tên.

## Database `data/terminology/db/terminology.db`

- Tách riêng khỏi `library.db`: dữ liệu lớn (khoảng 100 nghìn thuật ngữ, vài trăm nghìn lần xuất hiện) và xoá / dựng lại không đụng thư viện.
- Nối với sách bằng **stem**. Cần lĩnh vực thì mở thêm `library.db` ở chế độ chỉ đọc.
- **Dựng lại được hoàn toàn từ file** (bước 2). Không chứa định nghĩa hay nội dung trang học.

| Bảng | Một dòng là | Trường |
|---|---|---|
| `terms` | một thuật ngữ | `key` PK, `name`, `category`, `level` |
| `mentions` | một lần xuất hiện | `key`, `book` (stem), `chapter`, `page`, `source` (`note` \| `index`), `parent` (key, có thể trống), `status` (chỉ với `note`) |
| `links` | một quan hệ | `a`, `b`, `type` (`see` \| `sub` \| `co`), `weight`; PK (a, b, type) |
| `aliases` | một tên gọi khác | `alias` PK, `key` |

- Sổ tay và Index **cùng cấu trúc**, chỉ khác `source`.
- Trùng nhau (ví dụ "attention mechanism" vừa được ghi tay vừa có trong Index) thì là **một** dòng `terms` và hai dòng `mentions`. App gắn nhãn "Bạn ghi".
- `co` = hai thuật ngữ cùng xuất hiện trên một trang ở ≥ 2 cuốn; `weight` là số cuốn.

## Pipeline

```
 ┌─ Anh/chị ghi sổ tay (notes/<stem>.md) ───────┐
 │                                               ▼
 Bước 1 TRÍCH ─► Bước 2 GỘP ─► Bước 3 NHÓM ─► Bước 4 VIẾT FILE ─► (Bước 5 GIF)
 không AI        không AI      AI ít            AI từng thuật ngữ    không AI
```

| Bước | Đầu vào | Làm gì | Ghi ra | Chạy lại |
|---|---|---|---|---|
| **0. Sổ tay** | Anh/chị ghi | Điền `key` trống; tạo khung chương | `notes/<stem>.md` | Chỉ thêm `key` |
| **1. Trích** | PDF/EPUB (Index trong bookmark), hoặc `index/<stem>.txt` | Tên, trang in → trang PDF, chương, mục cha, see also; danh sách hình | `index/<stem>.json` | Bỏ qua cuốn có file sách chưa đổi |
| **2. Gộp** | Mọi `index/*.json` + mọi sổ tay + `merges.json` + `scopes/*.json` | Băm key, gộp số nhiều / acronym → bí danh, tạo `links` | `terminology.db` | Dựng lại toàn bộ trong một transaction |
| **3. Nhóm** (AI) | Thuật ngữ của một phạm vi | Đặt cụm (lần đầu), chọn `category` + tầng | `scopes/<lĩnh vực>.json`; điền `category` trống trong sổ tay | Chỉ xếp thuật ngữ chưa có nhóm; giữ `ban`; `redo` thì đề xuất lại |
| **4. Viết file** (AI) | Một thuật ngữ: định nghĩa trong sổ + đoạn trích tiếng Anh ở trang sách + danh sách hình + thuật ngữ liên quan | Viết các mục của file thuật ngữ | `terms/<key>.md` | Bỏ qua file đã có; không ghi đè mục `ban`; hết quota thì "Chạy tiếp" |
| **5. GIF** | Khối sơ đồ | Chụp từng bước (Edge headless, xoá profile) rồi ghép bằng Pillow | Cạnh file thuật ngữ | Chỉ khi bấm |

- **Bước 4 chạy cho:** mặc định mọi mục sổ tay của các cuốn được chọn, cộng thêm thuật ngữ chọn trên bản đồ / lộ trình. Không tự chạy cho cả nghìn thuật ngữ Index.
- **Đoạn trích:** câu chứa thuật ngữ ± 1 câu, tối đa 3 cuốn, mỗi đoạn ≤ 400 ký tự. Tổng đầu vào ≤ 8.000 ký tự.

**Hàng đợi chung:**
- Lượt `kind: "term"` dùng chung `year = "terms"` và `title = "Thuật ngữ"`, nên mỗi lúc chỉ có một lượt Terminology. Tên phạm vi lấy từ `options.scope_name`.
- `steps`: `"12"` chạy ở làn quick; `"3"`, `"4"` chạy ở làn ai.
- `keys`: stem (bước 1) hoặc key thuật ngữ (bước 4).
- `options`: `field`, `scope_name`, `model`, `redo`.

**Lệnh** `src/code/terminology/run.py`:
- Mã thoát: 0 ok, 1 lỗi, 75 hết quota, 130 dừng.
- Gọi model qua `utils/llm.py`. Prompt đặt ở `src/instructions/term_*.md`.
- Đầu ra của AI là JSON có kiểm tra schema; lô hỏng thì báo lỗi lô đó, không ghi bậy.

**Trước khi chạy bước 3–4:** app hiện ước tính số lần gọi AI.

## Giao diện (khu Terminology, chỉ admin)

Theo bản xem trước:
- gọn, lề 12px;
- 8 màu cụm theo thứ tự cố định, chạy cả nền sáng lẫn nền tối;
- nhãn chữ luôn dùng màu mực;
- tự viết bộ vẽ SVG, không dùng d3.

Các thẻ:
- **Sổ tay:** chọn cuốn → danh sách chương → các mục. Thêm nhanh, sửa, Đổi tên, đổi `status`. App đọc lại khi file đổi (hash); nếu file vừa bị sửa ở nơi khác thì hỏi "Tải lại?".
- **Thuật ngữ:** bảng tra, tìm không dấu, lọc theo cụm / sách / nguồn / status.
- **Bản đồ:**
  - Cây phân tầng: phạm vi › cụm › thuật ngữ › mục con, mở/đóng nhánh, liên kết chéo theo làn bên phải phần chữ;
  - Tầng học: 3 tầng × cụm, mũi tên học trước → học sau;
  - Mạng liên kết: force graph, nhãn tự né nhau.
- **Lộ trình:** chặng theo cụm và tầng, "Học tiếp".
- **Trang học:** hiển thị `terms/<key>.md`; trục tiến độ đánh số ở mép trái; mục lục và "Tuỳ biến thẻ" ở khung phải; sơ đồ động; hình trong sách.
- **Xử lý:** chọn lĩnh vực hoặc sách, chạy từng bước, xem ước tính.
- **Đọc trong sách:** PDF mở đúng trang. Chương đã dịch (có `done/`) thì có thêm "Đọc bản dịch".

## Thứ tự xây

| Giai đoạn | Gồm | AI |
|---|---|---|
| **A** | Hàm băm; đọc/ghi sổ tay; bước 1–2; `terminology.db`; lượt `term`; API; thẻ Sổ tay, Thuật ngữ, Bản đồ (3 cách xem), Xử lý; mở PDF đúng trang | Không |
| **B** | Bước 3 (nhóm, tầng, điền `category`), bước 4 (file thuật ngữ), thẻ Lộ trình | Có |
| **C** | Trang học đầy đủ, bộ vẽ sơ đồ động 7 kiểu, Lưu GIF, hình trong sách, bôi đen để thêm vào sổ ở thẻ Đọc của Translate, Đọc bản dịch | Có |

Mỗi giai đoạn có kế hoạch riêng, viết khi bắt đầu giai đoạn đó.

## Không làm

- Không dịch sách để lấy thuật ngữ. Không đọc toàn văn bằng AI. Không dùng embedding.
- Không lấy thuật ngữ từ mục lục.
- Không cho viewer vào Terminology ở đợt này.
- Không có chức năng tách một thuật ngữ đã gộp.

## Không được xảy ra

- Ghi vào `BOOKS/`, `datas/` hay thư mục dịch của Translate.
- AI ghi đè phần anh/chị đã viết hoặc sửa (`definition` trong sổ, mục `ban` trong file thuật ngữ, `category` anh/chị đặt).
- Mất dữ liệu khi xoá `terminology.db`.
- Chạy bước AI khi chưa hiện ước tính.
- Hai lượt Terminology chạy cùng lúc.

## Kiểm thử

- Bộ đọc Index:
  - PDF dựng bằng pymupdf theo ba kiểu (hai cột, thụt lề, dòng nối tiếp, dòng chỉ có số, see also, `123-5`);
  - page label và độ lệch trang;
  - EPUB có liên kết;
  - file `.txt` dán tay.
- Hàm băm và chuẩn hoá.
- Sổ tay:
  - đọc/ghi giữ nguyên chữ;
  - điền `key`;
  - trùng key;
  - status viết thường;
  - Đổi tên.
- Gộp: số nhiều, acronym, `merges.json`, `co` ≥ 2 cuốn, mục trùng giữa sổ tay và Index.
- API: chỉ admin; lượt `term` vào đúng làn.
- `node --test`: dàn cây, xếp tầng, đặt nhãn không đè, chuẩn hoá tìm kiếm.
- Kiểm tra trên trình duyệt: Edge headless, dữ liệu tạm, chặn `POST /api/queue`, xoá profile.

## Để builder quyết

- Tên hàm, biến, file theo quy tắc của dự án.
- Cách gộp số nhiều / acronym chi tiết.
- Mỗi nút giữ tối đa bao nhiêu liên kết `co`.
- Cách mở PDF đúng trang.

## Đã làm (giai đoạn A, 2026-11-27)

- **Server** (`src/code/terminology/`):
  - `keys` (key, các dạng bí danh), `paths`, `changelog`;
  - `notes` (đọc / điền key / thêm, sửa, đổi tên, chuyển chương, xoá; giữ BOM, CRLF và mọi chữ khác);
  - `db`, `sync` (sổ tay → DB, so với bản đã biết `db/snap/<stem>.json` để ghi nhật ký);
  - `scope` (lĩnh vực, sách, chỉ đọc `library.db`);
  - `extract` (bước 1: O'Reilly / Manning / Packt, EPUB qua liên kết, file `.txt` dán tay, nhãn trang hoặc độ lệch trang, chương, hình);
  - `merge` (bước 2);
  - `run` / `service` (lượt `term` của hàng đợi chung);
  - `api` (`/api/terms/*`, chỉ admin).
- **Web** (`js/terminology/`): `index` (4 thẻ), `notes`, `terms`, `process`, `mapview` (3 cách xem), `map` / `status` (hàm thuần), `api`, `css/terminology.css`.
- **Test:** `tests/terminology/` (keys, changelog, notes, sync, scope, extract với PDF tự dựng, merge, run), `tests/app/test_terminology_api.py`, `tests/web/terminology.test.mjs`, cùng `queue.test.mjs` và `areas.test.mjs` đã cập nhật.
- **Kiểm tra trên Edge headless** bằng thư viện tạm (3 PDF giả có Index), chặn `POST /api/queue`: 21 bước đều đạt (sổ tay thêm / đổi trạng thái / đổi tên / 409 / tải lại; tra cứu, gộp; cây, tầng, mạng, nền tối; Xử lý gửi đúng lượt; nhật ký); không có lỗi JavaScript.

**Những chỗ khác bản thiết kế** (*quyết định của Claude*, xem sổ tiến độ `.superpowers/sdd/18_app_terminology_plan/progress.md`):
- Thêm cột `mentions.pdf` (chỉ số trang trong file) cạnh `page` (trang in).
- Mỗi trang trong một khoảng Index (`12-15`) là một lần xuất hiện, tối đa 30 trang. Index tính từ bookmark "Index" tới mục kế tiếp trong mục lục.
- Key của một nhóm chỉ có trong Index là key của tên dài nhất, bỏ acronym trong ngoặc, giữ chữ như sách viết. Nhóm có tên do anh/chị ghi thì lấy key của mục sổ tay.
- `merges.json` dùng khoá `gop` / `khong_gop`. Route Không gộp là `POST /api/terms/khonggop`.
- Thêm `GET /api/terms/where` (trang in → chỉ số trang PDF) để nút "Mở trang" của sổ tay mở đúng chỗ.
- Tầng 1 của bản đồ: thuật ngữ có số cuốn ≥ max(2, min(14, ⌈0,28 × số sách của lĩnh vực⌉)) và không có mục cha.
- Bản đồ của lĩnh vực lớn bắt đầu ở "Số cuốn ≥" giữ khoảng 250 thuật ngữ. Bản đồ nhỏ đặt tâm các cụm gần nhau hơn.
- Khung chương của sổ tay bỏ qua Index, Bibliography, References, About the author(s), Colophon.

**Sửa sau buổi xem lại cuối** (người soát độc lập: 0 lỗi nghiêm trọng, 8 lỗi quan trọng, 10 lỗi nhỏ; sửa hết, mỗi lỗi có test hỏng trước). 479 test Python, 77 test web đạt; kiểm tra trình duyệt 21/21.
- Sổ tay viết CRLF (Windows) giữ nguyên CRLF khi app điền key hay sửa mục.
- Xoá cả file sổ tay: nhật ký vẫn ghi từng mục kèm định nghĩa cũ.
- Gộp hai thuật ngữ cùng có trong sổ tay: đi đúng chiều (về thuật ngữ đích), lần đồng bộ sau vẫn giữ.
- `X (Y)` chỉ là một thuật ngữ khi Y đúng là chữ viết tắt của X: `large language models (LLMs)` gộp, `Lambda (AWS)` không gộp với `AWS`.
- Xoá mục có dấu `/` (CI/CD): route xoá nhận tên qua query `?name=`.
- Bookmark Index có các mục con A, B, C: đọc đủ mọi trang Index.
- Mục nằm ngoài mọi chương sửa được; thêm mục mới mới cần chương.
- Bước gộp nhanh hơn khoảng 3 lần (60 cuốn × 3.000 dòng: 6,1 s → 2,2 s); DB bận thì chờ tới 60 s thay vì báo lỗi.
- Lỗi nhỏ: bí danh hiện đúng cách viết, nút đổi tên thành "Không gộp"; thêm / đổi tên trùng tên đã có bị từ chối; file `.txt` dán tay bị xoá thì bỏ luôn kết quả cũ; mỗi thuật ngữ tối đa 6 liên kết "cùng trang"; xoá nhóm trong sổ thì xoá trong bảng tra; PUT vào sổ đã xoá trả 409; tên sách dạng đường dẫn bị từ chối; bấm nhanh không còn hiện nhầm cuốn / thuật ngữ.
- `terminology.db` lên phiên bản 2 (thêm `aliases.name`): DB cũ tự xoá và dựng lại từ file khi mở.

## Đã làm (giai đoạn B, thử 50 thuật ngữ, 2026-11-27)

- **Bước 4** (`run.py -s 4`): `terminology/excerpt.py` (đoạn trích ở đúng trang PDF: câu chứa thuật ngữ ± 1 câu, ≤ 400 ký tự, tối đa 3 cuốn, tổng ≤ 8.000), `termfile.py` (đọc/ghi `terms/<key>.md`, mục `ban` không bị ghi đè, `category` đặt tay giữ nguyên), `write.py` (chọn thuật ngữ, gọi model từng thuật ngữ, kiểm JSON, thử lại một lần, ghi nhật ký `ai … VIẾT`). Prompt `src/instructions/term_write.md`. Mục "Đọc trong sách" do app viết từ các lần xuất hiện (trang gộp thành khoảng 27–33).
- **Chọn thuật ngữ** (`--top N --field <id>` hoặc `--keys`): gặp ở nhiều cuốn nhất, bỏ mục rác, từ quá chung (models, architecture, features…), tên hãng (OpenAI, Anthropic, ChatGPT…) và "AI X" khi đã có "X".
- **Đã chạy:** 50 thuật ngữ của AI Agents (lĩnh vực 216) bằng Claude CLI (`non-claude`, 3 song song): 50/50 file, 0 lỗi; 46 thuật ngữ có 3 đoạn trích, 4 có 2.
- **Giao diện:** Terminology › Tra cứu › **Trang học** (`js/terminology/study.js`): danh sách 50 trang, trục số mục, mục lục bên phải, câu hỏi bấm để xem đáp án, Liên quan bấm được; bảng Thuật ngữ có nhãn "Trang học" và nút "Mở trang học". API `GET /api/terms/page/{key}`; danh sách / chi tiết / số liệu có cờ `page`.
- **Thử ngẫu nhiên một cuốn (Agentic Mesh):** `run.py -s 4 --books "Agentic Mesh (2026)" --random 50 --seed 2026`. Chỉ chọn thuật ngữ từng là mục chính trong Index (mục con kiểu "origins of", "benefits of" bị bỏ), đoạn trích và "Đọc trong sách" ưu tiên cuốn đó. Tìm đoạn trích theo nhiều cách viết của tên (số ít, phần trong ngoặc, viết tắt, "X, Y" → "Y X", "a/b"), khớp nguyên từ, nối chữ ngắt dòng bằng gạch nối Unicode; sách diễn đạt khác thì lấy câu chứa đủ các từ chính. 47/50 trang có đoạn trích. Trang học có ô chọn phạm vi (`GET /api/terms/pages`).
- **Chưa làm:** bước 3 (gom cụm, tầng): mỗi trang hiện tự đặt tên cụm nên tên cụm chưa thống nhất; chạy bước 4 qua hàng đợi chung từ app (có ước tính trước khi chạy); sơ đồ động (giai đoạn C).

