# 4. Lĩnh vực: cây 3 cấp, nhóm tab và gợi ý tự động

Trang này giải thích các file:
- `data/taxonomy.txt`, `data/taxonomy_map.txt`
- `services/taxonomy.py`
- `services/retaxonomy.py`
- `services/classifier.py`
- `repositories/fields.py`

Thiết kế của cây hiện tại (vì sao chia như vậy, bảng đối chiếu với cây tiếng Việt cũ): [../step/02_taxonomy_en.md](../step/02_taxonomy_en.md).

## Cây lĩnh vực nằm ở đâu?

Có hai nơi, mỗi nơi một vai trò:

| Nơi | Vai trò |
|-----|---------|
| `data/taxonomy.txt` | Bản bạn sửa bằng tay: thêm lĩnh vực mới. Mỗi cấp thụt vào 2 dấu cách. |
| bảng `fields` trong `library.db` | Bản app dùng thật. Sách được gắn vào `fields.id`. |

Cây gồm 23 lĩnh vực lớn bằng tiếng Anh, chia vào 5 nhóm, cộng `Uncategorized` cho sách chưa xếp được. Ví dụ trong `taxonomy.txt`:

```
[Cybersecurity]                       ← nhóm: chỉ để gom tab, không phải một cấp
Malware & Reverse Engineering         ← cấp 1
  Malware Analysis                    ← cấp 2 (nhánh, mỗi nhánh một lộ trình học)
    Ransomware                        ← cấp 3 (sâu nhất)
```

Nhiều lĩnh vực chưa có sách: đó là **chỗ dành sẵn**. Giao diện ẩn chúng, nhưng LLM vẫn thấy chúng trong danh sách hợp lệ khi viết tóm tắt (trang 11), nên sách mới về ICS hay AWS vào đúng chỗ.

## `taxonomy.parseTree(text)`: đọc và kiểm tra file

Hàm đi từng dòng, bỏ qua dòng trống và dòng bắt đầu bằng `#`.
- Dòng `[Tên nhóm]` (viết sát lề) mở một nhóm cho các lĩnh vực cấp 1 bên dưới.
- Các dòng khác: cấp = `số dấu cách ÷ 2 + 1`. Hàm trả về `(cấp, tên, nhóm)`.

Hàm báo lỗi (`InvalidInput`) kèm số dòng khi:
- thụt lề không chia hết cho 2;
- sâu quá 3 cấp (`MAX_FIELD_DEPTH` trong `config.py`);
- nhảy cóc cấp, ví dụ cấp 1 rồi xuống thẳng cấp 3;
- tên có dấu `/`. Dấu này dùng để ghi đường dẫn lĩnh vực như `Malware & Reverse Engineering/Malware Analysis`.

`parse()` (chỉ trả `(cấp, tên)`) và `treePaths()` (danh sách đường dẫn đầy đủ) dùng lại hàm này.

## `taxonomy.seed(con, file)`: đưa vào cơ sở dữ liệu

Chạy mỗi lần mở app và mỗi lần **Quét lại**. Hàm giữ một "ngăn xếp" các lĩnh vực cha đang mở. Với mỗi dòng:
1. Cắt ngăn xếp còn đúng `depth - 1` phần tử; phần tử cuối là cha.
2. `fields_repo.find_child(name, parent)` kiểm tra lĩnh vực đã có chưa. Chưa có thì `fields_repo.create()` thêm vào.
3. `fields_repo.place()` ghi thứ tự (`sort`) theo file, và nhóm (`grp`, migration v4) cho lĩnh vực cấp 1.

Hàm **chỉ thêm, không bao giờ xoá hay đổi tên**. Xoá một dòng trong file không làm mất lĩnh vực đang gắn với sách. Chạy lại bao nhiêu lần cũng được (`test_taxonomy_seed_is_idempotent`). `seedTree()` là phần thân, không tự mở transaction, để `retaxonomy` gọi trong transaction của nó.

## Đổi cả cây: `python -m app retaxonomy [--apply]`

Muốn đổi tên, xoá hay chuyển lĩnh vực đang có sách thì `seed()` không làm được. Dùng `services/retaxonomy.py`:

1. Sửa `taxonomy.txt` thành cây mới.
2. Ghi `data/taxonomy_map.txt`:
   ```
   Old/Path -> New/Path                         # mặc định cho mọi cuốn đang ở lĩnh vực cũ
   @Tên file bỏ đuôi -> New/Path; New/Path      # riêng một cuốn, lĩnh vực chính đứng đầu
   ```
3. Chạy `retaxonomy` (không sửa gì). Lệnh in kế hoạch và báo **lỗi** nếu:
   - một lĩnh vực cũ đang được cuốn có tóm tắt dùng mà chưa có trong bảng đối chiếu;
   - đích đối chiếu không có trong cây mới;
   - dòng `@` ghi tên một cuốn không có trong thư viện.
4. Hết lỗi thì chạy `retaxonomy --apply`. `applyMove()` làm theo thứ tự:
   1. `backupAll()`: database (SQLite backup API), `summaries/`, `paths/`, hai file taxonomy, chép vào `data/backup/<ngày_giờ>_retaxonomy/`;
   2. trong một transaction:
      - `seedTree()`;
      - cuốn có tóm tắt hoặc đã sửa tay được gán lĩnh vực mới;
      - cuốn có lĩnh vực do máy đoán bị xoá lĩnh vực cũ;
      - xoá mũi tên lộ trình và lĩnh vực cũ;
      - `classifier.guessMissing()` đoán lại;
      - cập nhật `meta_hash`;
   3. sau khi transaction xong:
      - `swapFields()` chỉ thay phần `## Lĩnh vực` của các file tóm tắt, giữ nguyên dòng `by:`;
      - file lộ trình do LLM viết bị xoá, vẫn còn trong bản sao lưu;
      - file lộ trình bạn chỉnh tay (`by: ban`) được chuyển vào `data/paths/_legacy/`.

Chạy lại lần hai không đổi gì thêm. Test: `tests/management/test_retaxonomy.py`.

## Gợi ý lĩnh vực tự động: `classifier.py`

Mới quét vào, sách chưa có lĩnh vực. Để kệ sách lọc được ngay, `classify_unassigned(con)` đoán lĩnh vực cho mọi cuốn chưa có, rồi đặt `fields_auto = 1`. Giao diện hiện những cuốn này với ghi chú vàng *"Gợi ý tự động… chưa duyệt"*; nút lọc **Lĩnh vực chưa duyệt** gom chúng lại.

### `guess(title, origin)`

1. **Theo tên sách**: lần lượt thử các luật trong `TITLE_RULES`. Mỗi luật là một cặp (biểu thức tìm trong tên viết thường, đường dẫn lĩnh vực):
   ```python
   (r"ransomware", f"{MALW}/Ransomware"),
   (r"malware",    MALW),            # MALW = "Malware & Reverse Engineering/Malware Analysis"
   ```
   - Luật cụ thể đứng trước luật chung, nên sách về ransomware vào "Ransomware" chứ không vào "Malware Analysis".
   - Lấy tối đa 2 lĩnh vực (`MAX_GUESSES`), và không lấy hai lĩnh vực trên cùng một nhánh.
2. **Theo thư mục cũ**: nếu tên không khớp luật nào, dùng `FOLDER_RULES` với cột `origin` (trang 3), ví dụ thư mục `MALWARE` thì vào "Malware Analysis".
3. Vẫn không khớp thì xếp vào **`Uncategorized`** (`FALLBACK`).

Gợi ý tự động chỉ là bước đầu. Hai cách thay nó bằng thông tin chính xác:
- Tóm tắt do LLM viết (trang 11) đặt `fields_auto = 0` và `meta_by = "claude"`.
- Bạn sửa trong app (**Sửa thông tin**): đặt `fields_auto = 0` và `meta_by = "ban"`.

## Trên giao diện: đếm, ẩn lĩnh vực trống, nhóm tab

Một cuốn gắn vào "Ransomware" cũng phải được tính cho "Malware Analysis" và "Malware & Reverse Engineering". Việc này làm ở trình duyệt (`store.js`):

- `decorate(book)`: với mỗi `field_id` của sách, `fieldTrail(id)` trả về chuỗi từ gốc đến lĩnh vực đó. Mọi phần tử của chuỗi được gộp vào `book.fieldSet`.
- `fieldCounts()` cộng mỗi cuốn một lần cho mỗi lĩnh vực trong `fieldSet`, có tính bộ lọc đang chọn. Đó là các con số trên tab và chip.
- `tree.total` đếm như vậy nhưng trên **cả thư viện**, không tính bộ lọc. Từ đó:
  - `hasBooks(id)` cho biết lĩnh vực có sách hay không;
  - `shownRoots()` và `shownChildren(id)` bỏ lĩnh vực trống ở tab, ô tổng quan, hàng chip và sơ đồ Roadmap;
  - ô chọn lĩnh vực trong **Sửa thông tin** (`fieldPicker.js`) vẫn hiện đủ để bạn gán được vào chỗ dành sẵn.
- `rootGroups()` gom các lĩnh vực lớn theo `grp`. **Nhóm là một mức duyệt** (`state.group`, được nhớ qua `storage`):
  - `tabs.js` vẽ 2 hàng. Hàng trên gồm **Tất cả** và các nhóm, mỗi nhóm có số cuốn (`fieldCounts()` có khoá `g:<nhóm>`). Hàng dưới là các lĩnh vực lớn của `activeGroup()`, tức nhóm của lĩnh vực đang chọn, hoặc nhóm chọn riêng;
  - bấm một nhóm đặt `{ group, selectedField: null }`. `visibleBooks()` khi đó lọc theo `book.groups`, tập các nhóm của mọi lĩnh vực của cuốn đó, tính trong `decorate()`;
  - `hero.js` có trang riêng cho nhóm (tiêu đề, số liệu, ô các lĩnh vực của nhóm). Trang "Tất cả sách" chia ô tổng quan thành 5 nhóm;
  - Roadmap (sơ đồ, lộ trình theo nhánh) cũng chỉ lấy các lĩnh vực của nhóm đang chọn.
- Màu và mã của từng lĩnh vực lớn nằm trong `fieldStyle.js`, mỗi nhóm một dải màu.

![Chọn chip Malware Analysis](images/man-hinh/02-chon-linh-vuc.png)
