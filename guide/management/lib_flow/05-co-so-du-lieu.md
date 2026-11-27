# 5. Cơ sở dữ liệu

![Các bảng và quan hệ](images/so-do/04-co-so-du-lieu.svg)

Trang này giải thích các file:
- `db/schema.sql`
- `db/connection.py`
- `repositories/books.py`
- `repositories/fields.py`
- `config.py`

## Các bảng (`db/schema.sql`)

| Bảng | Một dòng là | Cột đáng chú ý |
|------|-------------|----------------|
| `books` | một cuốn sách | `stem`: tên file bỏ đuôi, duy nhất. PDF và EPUB cùng `stem` thì chung một dòng.<br>`summary`, `learn`: hai đoạn tóm tắt.<br>`meta_by`: ai viết thông tin (`auto`, `claude`, `ban`).<br>`reviewed` (migrate_009): `1` là admin đã duyệt ("Đã duyệt"); LLM không ghi đè, như `ban`. Cột riêng vì `meta_by` có ràng buộc `CHECK` mà SQLite chỉ đổi được bằng cách dựng lại bảng.<br>`fields_auto`: `1` là lĩnh vực chưa duyệt.<br>`status`: `chua_doc`, `dang_doc`, `da_doc`.<br>`origin`: thư mục gốc của file lúc nhập (không hiện trên giao diện).<br>`missing`: `1` là không còn file. |
| `files` | một file trên đĩa | `format`: `pdf` hoặc `epub`.<br>`size`, `pages`.<br>`has_text`: `0` là bản scan. |
| `fields` | một lĩnh vực | `parent_id`: lĩnh vực cha.<br>`depth`: 1–3.<br>`sort`: thứ tự giống trong `taxonomy.txt`.<br>`grp` (migrate_004): nhóm tab của lĩnh vực cấp 1, lấy từ dòng `[Nhóm]`. |
| `book_fields` | "sách X thuộc lĩnh vực Y" | khoá chính gồm cả hai cột, nên không gắn trùng. |
| `tags`, `book_tags` | tag và gắn tag | tag không còn sách nào dùng sẽ tự bị xoá (`set_tags`). |
| `book_links` (migrate_003) | một mũi tên lộ trình "đọc A trước B" | `field_id`: nhánh; `from_id`, `to_id`, `note`; `UNIQUE(field_id, from_id, to_id)`. SQL ở `repositories/links.py`. |
| `path_branches` (migrate_003) | ai viết lộ trình của một nhánh | `by`: `claude` hoặc `ban`; `md_hash` của `data/paths/<nhánh>.md`. |
| `book_marks` (migrate_007) | một dấu admin gắn cho sách | `mark`: `yeu_thich`, `quan_trong`, `chu_y`, `xem_them`, `chua_day_du`; khoá chính `(book_id, mark)`. Migration tự gắn `chua_day_du` cho cuốn có "chưa xong" trong tên file. |
| `branch_layout` (migrate_006) | vị trí một cuốn trên bảng lộ trình nhánh đã xếp tay | `field_id`, `book_id`, `step` (cột trong cấp, 0 = Cột 1), `sort`. Số cột mỗi làn: `path_branches.columns` và `custom_paths.columns` (migrate_008). |
| `custom_paths`, `custom_path_books` (+ `step`, migrate_006), `custom_path_links` (migrate_005) | lộ trình riêng admin tự dựng, sách của nó, mũi tên của nó | `slug` = tên file `data/paths/custom/<slug>.md`; `md_hash`. SQL ở `repositories/custom_paths.py`, trang 13. |

`ON DELETE CASCADE` trên các khoá ngoại: xoá một cuốn thì file, lĩnh vực đã gắn và tag đã gắn của cuốn đó tự biến mất theo.

## Hai quy tắc bạn yêu cầu được giữ ngay trong cơ sở dữ liệu

Quy tắc nằm trong cơ sở dữ liệu thì không đoạn code nào, kể cả viết sai sau này, vượt qua được.

| Quy tắc | Cách giữ trong `schema.sql` | Kiểm tra thêm ở |
|---------|-----------------------------|-----------------|
| Một cuốn **tối đa 5 lĩnh vực** | trigger `book_fields_max`: trước khi thêm dòng vào `book_fields`, đếm số lĩnh vực của cuốn đó; đã đủ 5 thì từ chối. | `services/books.update_book()` báo lỗi tiếng Việt; `schemas.BookUpdate` giới hạn danh sách 5 phần tử; `fieldPicker.js` khoá ô thứ 6. |
| Cây **tối đa 3 cấp** | `CHECK (depth BETWEEN 1 AND 3)` cộng trigger `fields_depth`: cấp của con phải bằng cấp của cha cộng 1. | `taxonomy.parse()` báo lỗi theo số dòng. |

Hai giới hạn này cũng được khai báo trong `config.py` (`MAX_FIELDS_PER_BOOK = 5`, `MAX_FIELD_DEPTH = 3`) cho code Python và giao diện dùng. Muốn đổi thì phải sửa **cả hai nơi**: `config.py` và một migration mới.

## `db/connection.py`

| Hàm | Làm gì |
|-----|--------|
| `connect(db_path)` | Mở file SQLite và cho phép đọc kết quả theo tên cột (`row["title"]`). Bật khoá ngoại và chế độ WAL (đọc và ghi cùng lúc không chặn nhau), rồi gọi `migrate()`. |
| `migrate(con)` | `MIGRATIONS` là danh sách các script nâng cấp. Phần tử thứ nhất là `schema.sql`. Hàm chạy những script có số thứ tự lớn hơn `PRAGMA user_version` hiện tại, mỗi script trong một giao dịch, rồi cập nhật số phiên bản. |
| `transaction(con)` | Dùng với `with transaction(con):`. Thành công thì `commit`, có lỗi thì `rollback`. |

**Khi cần thêm cột hay bảng mới:** thêm một chuỗi SQL vào cuối `MIGRATIONS`, ví dụ `"ALTER TABLE books ADD COLUMN rating INTEGER;"`. Đừng sửa `schema.sql` cũ. Lần mở app sau, DB cũ của bạn được nâng cấp mà không mất dữ liệu.

## Repositories: nơi duy nhất có SQL

Các tầng khác không viết SQL; chúng gọi hàm ở đây.

### `repositories/books.py`

| Hàm | Dùng bởi | Làm gì |
|-----|----------|--------|
| `find_by_stem(con, stem)` | scanner, metadata | tìm cuốn theo tên file bỏ đuôi (không phân biệt hoa thường) |
| `get(con, id)` | classifier | lấy một dòng `books` |
| `create(con, stem, title, year, marker, origin)` | scanner | thêm cuốn mới, trả về `id` |
| `update(con, id, **cột)` | scanner, services/books, metadata | sửa các cột trong danh sách `EDITABLE_COLUMNS`, tự ghi `updated_at`; cột lạ sẽ bị từ chối |
| `refresh_missing(con)` | scanner | đặt `missing` theo việc còn file hay không |
| `active_covers(con)` | scanner | `(id, cover)` của các cuốn còn file |
| `without_fields(con)` | classifier | các cuốn chưa có lĩnh vực nào |
| `all_files` / `files_of` / `add_file` / `delete_file` | scanner, services/books | làm việc với bảng `files` |
| `set_fields(con, id, field_ids, auto)` | classifier, metadata, services/books | thay toàn bộ lĩnh vực của cuốn và đặt `fields_auto` |
| `set_tags(con, id, names)` | metadata, services/books | thay toàn bộ tag; dọn tag không ai dùng |
| `list_for_api(con)` / `get_for_api(con, id)` | API | đọc sách cùng file, lĩnh vực, tag thành dạng JSON cho trình duyệt (qua `_assemble()`: 4 câu truy vấn cho cả thư viện thay vì 4 câu cho mỗi cuốn) |

### `repositories/fields.py`

| Hàm | Làm gì |
|-----|--------|
| `list_all(con)` | mọi lĩnh vực theo thứ tự `sort` |
| `paths(con)` | `{id: "Malware & Reverse Engineering/Malware Analysis/Ransomware"}` |
| `id_by_path(con)` | ngược lại: đường dẫn viết thường → `id`; dùng khi nhập JSON |
| `find_child(con, name, parent_id)` | tìm lĩnh vực con theo tên |
| `create(con, name, parent_id, sort)` | thêm lĩnh vực, tự tính `depth` |
| `existing_ids(con, ids)` | trong danh sách id, id nào có thật (để báo lỗi id lạ) |

## Xem dữ liệu bằng tay

File `data/library.db` mở được bằng phần mềm miễn phí *DB Browser for SQLite*. Nên đóng thư viện trước khi sửa trực tiếp.
