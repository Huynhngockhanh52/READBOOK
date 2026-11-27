# Luồng chạy code của chức năng Management (flow)

Folder này giải thích code thư viện sách: từng file làm gì, từng bước chạy ra sao, hàm nào gọi hàm nào. Mỗi trang có sơ đồ hoặc ảnh chụp màn hình.

Nếu chỉ cần cách dùng app, xem [../guide_lib.md](../guide_lib.md).

## Đọc theo thứ tự này

| # | Trang | Trả lời câu hỏi |
|---|-------|-----------------|
| 1 | [01-kien-truc.md](01-kien-truc.md) | Module gồm những phần nào, file nào nằm ở đâu trong READBOOK? |
| 2 | [02-khoi-dong.md](02-khoi-dong.md) | Double-click `KAHs_lib.bat` thì chuyện gì xảy ra? |
| 3 | [03-quet-sach-va-bia.md](03-quet-sach-va-bia.md) | Sách trong `BOOKS/` vào database thế nào, cover được tạo ra sao? |
| 4 | [04-linh-vuc.md](04-linh-vuc.md) | Cây lĩnh vực 3 cấp và gợi ý lĩnh vực tự động hoạt động thế nào? |
| 5 | [05-co-so-du-lieu.md](05-co-so-du-lieu.md) | Dữ liệu nằm ở bảng nào? Quy tắc "5 lĩnh vực, 3 cấp" được giữ ở đâu? |
| 6 | [06-api.md](06-api.md) | Browser nói chuyện với Python qua những endpoint nào? |
| 7 | [07-giao-dien.md](07-giao-dien.md) | Frontend chia module ra sao, render lại thế nào? |
| 8 | [08-mot-thao-tac.md](08-mot-thao-tac.md) | Theo dấu một cú bấm "Đang đọc" đi qua từng file. |
| 9 | [09-tom-tat-va-kiem-thu.md](09-tom-tat-va-kiem-thu.md) | Backup JSON, các lệnh CLI và bộ test. |
| 10 | [10-tai-khoan-phan-quyen.md](10-tai-khoan-phan-quyen.md) | Đăng nhập, admin duy nhất, viewer chỉ xem, mở cho LAN. |
| 11 | [11-tom-tat-bang-llm.md](11-tom-tat-bang-llm.md) | Prompt và lệnh `summarize` gọi `llm.py`; mỗi cuốn một file `.md`. |
| 12 | [12-roadmap-va-muc-luc.md](12-roadmap-va-muc-luc.md) | Mục lục phân cấp Part → Chương, số trang, thông tin sách; trang Roadmap (sơ đồ). |
| 13 | [13-lo-trinh-va-quan-tri.md](13-lo-trinh-va-quan-tri.md) | Lộ trình học: LLM nối sách theo nhánh, file `data/paths/*.md`, mũi tên chạy; trang Quản trị chạy tool; không gian lộ trình: lộ trình riêng (`data/paths/custom/`), bảng kéo thả đổi cấp độ và nối mũi tên. |
| 14 | [14-sach-moi-tu-dong.md](14-sach-moi-tu-dong.md) | Sách mới trong `BOOKS/adds`: đặt tên, chống trùng, tóm tắt, nối lộ trình tự động. |

## Ảnh trong folder này

- `images/so-do/`: sơ đồ (SVG). Mở bằng browser nếu trình xem Markdown không hiện.
- `images/man-hinh/`: ảnh chụp giao diện thật. Tạo lại bằng `node guide/management/lib_flow/capture-docs.mjs` khi app đang chạy; cần đặt `LIB_ADMIN_PASS` trước, xem đầu file script.

## Quy ước khi đọc

- `tênHàm()` là hàm Python hoặc JavaScript. Đường dẫn file tính từ folder `READBOOK/src/code/management/` (phần dùng chung: `src/code/app/`); test nằm ở `READBOOK/tests/management/`.
- Code cũ của module theo PEP 8 (`snake_case`). Code mới từ đợt có tài khoản/LLM/roadmap (`auth.py`, `toc.py`, `summary.py`, `users.py`, `paths.py`, `ingest.py`, `jobs.py`, `links.py`) theo quy tắc trong `READBOOK/.claude/CLAUDE.md`: hàm camelCase, tối đa 15 ký tự.
- "Tầng" là một lớp trong kiến trúc. Tầng trên chỉ gọi tầng ngay dưới nó, xem trang 1.
- Sửa code thì cập nhật trang tương ứng ở đây để tài liệu không lệch khỏi code.
