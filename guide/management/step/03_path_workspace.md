# 03. Không gian lộ trình (kéo thả) và lộ trình riêng

Ngày: 2026-11-14. Trạng thái: đã làm. Giải thích code: `guide/management/lib_flow/13-lo-trinh-va-quan-tri.md`, mục "Không gian lộ trình và lộ trình riêng". Hướng dẫn dùng: `guide/management/lib_admin.md` mục 5.

## Yêu cầu (lời anh/chị)

- "Cách vẽ mũi tên hơi khó, tôi nghĩ là kéo từ cuốn A qua B."
- "Tạo mới các lộ trình học, chứ không phải mỗi lĩnh vực chỉ có 1 lộ trình học."
- "Có button cho phép kéo các cuốn sách theo từng mức và có thể tìm kiếm sách để thêm."
- "Tạo một không gian làm việc cho quản trị, kéo thả các cuốn sách và có thể tạo một lộ trình mới."

## Ba quyết định anh/chị đã chọn

1. **Cấp độ:** vẫn 3 cấp, đổi tên hiển thị thành **Cơ bản / Trung cấp / Chuyên sâu**.
   - Khoá trong database giữ nguyên (`co_ban`, `trung_cap`, `nang_cao`), nên không phải chạy lại LLM.
   - `LEVEL_KEYS` vẫn đọc được tên cũ ("Nhập môn", "Nâng cao") trong các file tóm tắt đã có.
2. **Kéo thẻ sang cột khác thì đổi cấp của chính cuốn sách**, áp dụng ở mọi nơi.
   - Gửi `PATCH /api/books/{id}`; cuốn đó được đánh dấu `meta_by = 'ban'` và file tóm tắt được ghi lại.
   - Cùng một cuốn không thể có hai cấp khác nhau ở hai lộ trình.
3. **Lộ trình theo nhánh (LLM) vẫn là mặc định.** Lộ trình riêng được thêm bên cạnh: có tên, lấy sách từ bất kỳ lĩnh vực nào, và nhân bản được từ một nhánh.

## Những chỗ tôi tự quyết

- **Lưu trữ:** file `data/management/paths/custom/<slug>.md` là nguồn dữ liệu, cùng kiểu với tóm tắt và lộ trình nhánh. Database (migrate_005) chỉ là bản sao để truy vấn. Tên file (`slug`) lấy từ tên lộ trình lúc tạo, và không đổi khi đổi tên.
- **Luật mũi tên:** dùng lại `dropCycles()`: không vòng lặp, mỗi cuốn tối đa 3 mũi tên vào. Hai cuốn phải cùng nằm trong lộ trình.
- **Xoá lộ trình:** file được chuyển vào `data/management/backup/deleted_paths/`, không xoá hẳn.
- **Lộ trình nhánh chỉnh tay** mà `retaxonomy` để riêng trong `paths/_legacy/` được tự chuyển thành lộ trình riêng ở lần quét kế tiếp (`adoptLegacy()`).
- **Bảng kéo thả** là HTML (các cột và thẻ) với một lớp SVG vẽ mũi tên phủ lên trên. Bảng không dùng lại `pathGraph.js`, vì sơ đồ đó có bố cục cố định, khó kéo thả.
- **Người dùng bàn phím:** nút ‹ / › để đổi cấp; Enter trên chấm tròn rồi Enter trên thẻ đích để nối mũi tên.
- **Ai xem được:** viewer xem được lộ trình riêng ở Roadmap → Lộ trình riêng. Chỉ admin sửa được (`/api/admin/*`).
- **Trên điện thoại:** kéo thả HTML5 không chạy trên màn hình cảm ứng. Có thể dùng nút ‹ / › và chế độ bấm chấm rồi bấm thẻ. Không gian lộ trình chủ yếu dùng trên máy tính.

## Chưa làm

- Sắp xếp thứ tự thẻ trong một cột bằng tay. Hiện thứ tự theo chuỗi mũi tên, rồi theo tên.
- Ghi lý do cho từng mũi tên trên bảng. File `.md` vẫn ghi được `: lý do`, và nhập lại đúng.
