# Terminology: sổ tay thuật ngữ và bản đồ (giai đoạn A, không AI)

Thiết kế: `guide/terminology/step/18_app_terminology.md`. Kế hoạch đã làm: `18_app_terminology_plan.md`.

Mở app (`KAHs_lib.bat`), đăng nhập **admin**, bấm **Terminology** trên thanh trên cùng. Có bốn thẻ: **Sổ tay**, **Thuật ngữ**, **Bản đồ**, **Xử lý**. Tài khoản viewer và tài khoản lớp không thấy chức năng này.

## 1. Sổ tay: ghi khi đọc sách

Mỗi cuốn có một file sổ tay `data/terminology/notes/<tên file sách>.md`. Lần đầu mở sổ của một cuốn, app tạo file kèm khung chương lấy từ mục lục của sách. Các mục Index, Bibliography, References… ở cuối sách không được tạo thành chương.

Trên app:
- **Cột trái:** chọn lĩnh vực, tìm sách. Mỗi cuốn ghi trạng thái Index và số mục trong sổ (số "chưa hiểu" tô cam).
- **Cột giữa:** các chương. "Tất cả" hiện mọi chương.
- **Ô thêm nhanh:** gồm tên thuật ngữ hoặc cụm từ, trang, định nghĩa (để trống nếu chưa biết) và chương. Bấm **Thêm**.
- **Nhãn trạng thái** của từng mục: bấm để đổi vòng **Chưa xem → Chưa hiểu → Đã hiểu**.
- **Sửa:** đổi tên, trang, nhóm, trạng thái, chương, định nghĩa. Đổi tên thì key được tạo lại từ tên mới.
- **Mở trang:** mở file PDF của sách đúng trang in đã ghi. Sách EPUB chưa mở được theo trang (giai đoạn C).

Bạn cũng có thể mở file `.md` bằng trình soạn thảo (VS Code, Obsidian…) và sửa thẳng:

```markdown
---
book_id: Hands-On Large Language Models (2024)
---
## Ch.3 · Looking Inside Large Language Models

### attention mechanism
- key: a3f9c1e2b7
- page: 74
- category: Kiến trúc Transformer
- status: CHUA
- definition: Cơ chế để mô hình nhìn sang các từ khác trong câu
  rồi quyết định dựa vào từ nào nhiều hơn.
```

**Các trường:**
- `### tên` là thuật ngữ hoặc cụm từ, `## …` là chương.
- `key`: để trống, app tự điền. Key là mã băm của tên: chữ thường, bỏ dấu cách và dấu `-`, rồi băm sha1 và lấy 10 ký tự. Đổi tên bằng tay thì **xoá giá trị key**, app tạo lại.
- `page`: trang **in** trong sách.
- `status`:
  - `NON`: chưa xem (mặc định khi để trống);
  - `CHUA`: chưa hiểu, đang học;
  - `HIEU`: đã hiểu.

  Viết hoa hay thường đều được.
- `definition`: định nghĩa của bạn. Dòng tiếp theo thụt vào 2 dấu cách là phần tiếp của định nghĩa.

**Hai lưu ý:**
- File bị sửa bên ngoài trong lúc trang đang mở: lần lưu tiếp theo app báo "File sổ tay vừa được sửa ở nơi khác" và **không ghi đè**. Bấm **Tải lại** để thấy bản mới rồi sửa tiếp.
- Hai mục trùng key trong cùng một sổ: app chỉ dùng mục đầu và ghi `TRÙNG KEY` vào nhật ký.

## 2. Xử lý: trích Index và gộp (bước 1–2)

Chọn **lĩnh vực** (hoặc "Cả thư viện"), có thể tick vài cuốn, rồi bấm **Chạy bước 1–2**. Lượt "Thuật ngữ" chạy trong hàng đợi chung, ở làn nhanh, và **không gọi AI**. Mỗi lúc chỉ có một lượt Thuật ngữ.

**Bước 1, trích:**
- Đọc mục **Index** cuối sách: thuật ngữ, mục con, "see also", số trang. Số trang in được đổi ra trang PDF (dùng nhãn trang, hoặc số in ở đầu/chân trang).
- Kết quả ghi vào `data/terminology/index/<tên cuốn>.json`. File sách không đổi thì cuốn đó được bỏ qua.
- Cuốn không có Index trong bookmark: dán chữ của mục Index vào `data/terminology/index/<tên cuốn>.txt`. Mỗi mục một dòng, mục con thụt vào bằng dấu cách. Bước 1 đọc file này. App **không** lấy thuật ngữ từ mục lục.

**Bước 2, gộp:**
- Gộp mọi Index với mọi sổ tay vào `data/terminology/db/terminology.db`.
- Tên giống nhau thì là một thuật ngữ, ví dụ `LLMs` = `large language models (LLMs)`. Một chữ vừa bạn ghi vừa có trong Index là **một** thuật ngữ, có nhãn "Bạn ghi".
- Database dựng lại được hoàn toàn từ các file. Xoá đi rồi chạy bước 2 là có lại.

Cột phải của thẻ có khung hàng đợi và **Nhật ký thay đổi**. Nhật ký ghi mọi lần thêm, xoá, sửa trường (giá trị cũ → mới), đổi tên, gộp và trích. Nó lưu ở `data/terminology/logs/changes-YYYY-MM.log`, mỗi tháng một file. Mục bị xoá được ghi cả định nghĩa cũ.

## 3. Thuật ngữ: tra cứu, gộp, tách

- **Lọc:** tìm không dấu; lọc theo lĩnh vực, nguồn (Bạn ghi / Index) và trạng thái.
- **Bấm một dòng** để xem:
  - vị trí trong Index (ví dụ `agents › memory`);
  - các tên khác;
  - **có trong những cuốn nào**: chương, khoảng trang, nút **Mở trang**;
  - các liên kết: Thuộc về, Mục con, Xem thêm, Cùng trang.
- **Gộp vào…:** dùng khi hai tên là một khái niệm (RAG = retrieval-augmented generation).
- **Không gộp** (bên cạnh một tên khác): dùng khi app tự gộp nhầm.

Cả hai thao tác ghi vào `data/terminology/merges.json`, nên giữ qua mọi lần chạy lại.

## 4. Bản đồ: ba cách xem

Chọn lĩnh vực. Cùng một dữ liệu có ba cách xem:
- **Cây phân tầng:**
  - lĩnh vực › cụm › thuật ngữ › mục con (theo mục con của Index);
  - bấm cụm, hoặc thuật ngữ có `+n`, để mở hay đóng nhánh;
  - rê chuột lên một thuật ngữ thì các liên kết chéo hiện thành đường chạy theo làn bên phải phần chữ.
- **Tầng học:** 3 tầng (Cơ bản / Cốt lõi / Nâng cao) × các cụm. Chọn một thuật ngữ thì có mũi tên "học trước → học sau".
- **Mạng liên kết:**
  - kéo nút, lăn chuột để phóng to, kéo nền để di chuyển; nhãn tự né nhau;
  - "Quanh thuật ngữ" chỉ hiện một thuật ngữ và các thuật ngữ cách nó hai bước.

**Bộ lọc và màu:**
- Thanh "Số cuốn ≥" ẩn thuật ngữ ít gặp. Lĩnh vực lớn tự bắt đầu ở ngưỡng giữ khoảng 250 thuật ngữ.
- Bấm tên cụm ở hàng chú thích để ẩn hoặc hiện cụm đó.
- **Cụm tạm** ở giai đoạn A là các nhánh con của lĩnh vực. Giai đoạn B, AI sẽ gom cụm và xếp tầng.

## 5. Sắp có

- **Giai đoạn B** (có AI, ước tính trước khi chạy):
  - AI gom cụm, xếp tầng, điền `category`;
  - mỗi thuật ngữ một file `data/terminology/terms/<key>.md` do Claude hoặc Codex viết, gồm định nghĩa của bạn được làm rõ, giải thích, ví dụ, sơ đồ, câu hỏi;
  - thẻ Lộ trình.
- **Giai đoạn C:**
  - trang học (trục tiến độ, mục lục, tuỳ biến thẻ);
  - sơ đồ động và Lưu GIF;
  - hình trong sách;
  - bôi đen chữ trong thẻ Đọc của Translate để thêm vào sổ;
  - Đọc bản dịch.
