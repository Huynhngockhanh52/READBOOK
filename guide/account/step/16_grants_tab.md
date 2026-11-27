# 16. Tab "Cấp chương" trong trang Account

Ngày: 2026-11-19. Trạng thái: **đã làm** (duyệt: "duyệt"). Plan: [16_grants_tab_plan.md](16_grants_tab_plan.md). Việc nhỏ, chỉ sửa giao diện web; server giữ nguyên. Nối tiếp [15_app_account.md](15_app_account.md).

## Yêu cầu (lời anh/chị)

- "làm mượt một chút, chỗ cấp chương có thể cho một tab để làm tiện hơn, hiện tại hơi khó kiểm tra và tìm kiếm cũng như thao tác xử lý"
- Hai cách xem đề xuất: A (chọn từng lớp) và B (bảng so sánh các lớp). Anh/chị chọn: "Vừa A vừa B được không?". Bản đề xuất bên dưới: "duyệt".

## Vì sao

Hộp thoại cấp chương hiện có mấy chỗ bất tiện:
- chỉ lọc được theo tên sách;
- không lọc được "chỉ chương đã cấp" để soát lại;
- mỗi lần chỉ xem được một lớp, đổi lớp phải đóng rồi mở lại;
- phải bấm từng ô một.

## Cách làm đã chọn

| Cách xem | Là gì | Mạnh ở |
|---|---|---|
| **Theo lớp** (A) | Cột trái là danh sách lớp; bên phải là sách và chương của lớp đang chọn | Cấp chương cho một lớp, chạy tốt khi có nhiều lớp |
| **So sánh các lớp** (B) | Mỗi dòng là một chương, mỗi cột là một lớp | Nhìn một lần là thấy lớp nào được xem gì |

Có cả hai, đổi qua lại bằng một nút. Cả hai cùng sửa trên **một bản chưa lưu**.

```
[Tài khoản] [Cấp chương]
[Theo lớp | So sánh các lớp]  [Tìm sách hoặc chương…]  [Tất cả | Đã cấp | Chưa cấp]  [Mở hết | Thu hết]
Chưa lưu: lop-ai-k45 (+2 −1), lop-ml-k46 (+1)                         [Bỏ thay đổi] [Lưu]
```

### Chi tiết (*đề xuất của Claude, đã được duyệt cùng bản phác*)

- **Tab:** trang Account có hai tab, **Tài khoản** và **Cấp chương**. App nhớ tab và cách xem dùng lần trước. Nút "Cấp chương" ở mỗi dòng của tab Tài khoản chuyển sang tab Cấp chương, cách xem Theo lớp, chọn sẵn lớp đó. Hộp thoại cũ bỏ đi.
- **Tìm kiếm:** gõ không dấu cũng được (`fold`), tìm theo tên sách, tên chương và khoá chương. Khi đang tìm, sách nào có chương khớp thì tự mở và chỉ hiện các chương khớp. Tên sách khớp thì hiện cả cuốn.
- **Lọc:**
  - "Đã cấp" ở cách xem Theo lớp là chương lớp đang chọn được xem; ở cách xem So sánh là chương có ít nhất một lớp được xem. "Chưa cấp" là ngược lại.
  - Bộ lọc tính theo bản chưa lưu: những gì đang thấy là những gì sẽ được lưu.
- **Thao tác:**
  - Bấm vào cả dòng là tick hoặc bỏ tick.
  - Giữ **Shift** khi bấm thì tick hoặc bỏ tick cả đoạn chương đang hiện, từ chương bấm trước tới chương bấm sau, cùng một cuốn và cùng một lớp.
  - "Chọn hết" / "Bỏ hết" của một cuốn (Theo lớp) và ô tick đầu mỗi cuốn trong từng cột lớp (So sánh, có ba trạng thái hết / một phần / không) chỉ áp dụng cho những chương đang hiện sau khi lọc.
  - "Mở hết" / "Thu hết" mở hoặc thu mọi cuốn.
- **Chưa lưu:**
  - Đổi lớp hay đổi cách xem không mất phần đang tick.
  - Dòng "Chưa lưu" ghi từng lớp có thay đổi: thêm bao nhiêu, bớt bao nhiêu chương.
  - **Lưu** gửi `PUT /api/account/accounts/{id}/chapters` cho từng lớp có thay đổi. Lớp nào lỗi thì vẫn giữ phần chưa lưu của lớp đó và báo lỗi; các lớp khác vẫn lưu.
  - **Bỏ thay đổi** quay về bản đã lưu.
  - Đóng hay tải lại trang khi còn phần chưa lưu thì trình duyệt hỏi lại (`beforeunload`). Rời trang Account sang chức năng khác thì phần chưa lưu vẫn còn trong bộ nhớ của trang, quay lại là thấy.
- **Danh sách lớp** (cột trái của Theo lớp, cột của So sánh): chỉ tài khoản lớp, mỗi lớp ghi số chương theo bản chưa lưu. Lớp đang khoá có nhãn "khoá". Chưa có lớp nào thì hiện lời nhắc tạo ở tab Tài khoản.
- **So sánh:** cột đầu (cuốn, chương, trạng thái dịch/slide) dính bên trái. Nhiều lớp quá bề ngang thì bảng cuộn ngang.

## Không làm

- Không đổi server, API hay quyền.
- Không có "chép chương từ lớp khác" hay cấp theo mẫu. Có thể làm sau nếu cần.

## Kiểm thử

- Các hàm thuần (lọc theo tìm kiếm và bộ lọc, tính thêm/bớt so với bản đã lưu, chọn theo đoạn Shift, trạng thái ba mức của một cuốn) có test `node --test`.
- Kiểm tra trên Edge headless bằng dữ liệu tạm:
  - hai lớp, tìm theo tên chương, lọc "Đã cấp", Shift+bấm;
  - đổi cách xem mà vẫn giữ phần chưa lưu, Lưu cả hai lớp;
  - chụp ảnh ở 1536 và 1920, nền sáng và nền tối;
  - không có lỗi JavaScript; xoá profile Edge sau khi chạy.

## Đã làm, và chỗ khác thiết kế

Làm ngày 2026-11-19.
- Code: `js/account/picks.js` (các hàm thuần, 8 test node), `js/account/grants.js` (tab), `js/account/index.js` (hai tab), `css/account.css`.
- Hộp thoại cũ đã bỏ.
- Kiểm tra trên Edge headless bằng dữ liệu tạm, đạt cả 18 bước: tìm theo tên chương, Shift+bấm, lọc Đã cấp, So sánh, một lần Lưu cho hai lớp (kiểm qua API), Bỏ thay đổi, nút Cấp chương ở tab Tài khoản. Không có lỗi JS.

Những chỗ làm thêm hoặc khác bản thiết kế:
- Khi đang tìm hay lọc, mọi cuốn đang hiện đều mở, không chỉ cuốn có chương khớp, để soát cho nhanh. Cuốn bạn tự thu lại thì vẫn thu cho tới khi đổi ô tìm hay bộ lọc.
- Cuốn vừa được tick vẫn mở khi xoá ô tìm hay bỏ bộ lọc. Lần kiểm tra đầu cho thấy nó bị thu lại, rất khó chịu.
- Tìm kiếm coi dấu câu là khoảng trắng, nên `hands on` tìm được `Hands-On`.
- Nút "+ Tạo tài khoản lớp" chuyển xuống tab Tài khoản, vì phần đầu trang dùng chung cho cả hai tab.
- Số chương có dấu `*` khi lớp đó còn phần chưa lưu.
- Trang Account rộng như Translate và Slide.
- Sau review, sửa hai lỗi:
  - Lưu nhiều lớp mà có lớp lỗi thì thông báo lỗi bị thông báo "Đã lưu" che mất. Nay gộp vào một thông báo.
  - Shift+bấm không chọn được đoạn khi đang lọc "Đã cấp" / "Chưa cấp", vì chương bấm trước đã rời danh sách. Nay đoạn tính theo thứ tự chương của cả cuốn và chỉ đổi những chương đang hiện.
- Làm nốt một bước của plan còn sót: xoá một lớp ở tab Tài khoản thì bỏ luôn phần chưa lưu của lớp đó.
- Test: 10 test node cho `picks.js`; kiểm tra trên trình duyệt đạt cả 20 bước.

## Làm mượt (2026-11-19, "Sửa và làm mượt đi nìa")

Sửa hết các lỗi nhỏ còn lại của tab này, và các lỗi nhỏ còn lại của đợt 15.

Trong tab Cấp chương:
- **Lưu:** trong lúc lưu, hai nút bị khoá và hiện "Đang lưu…". Ô tick trong lúc đó vẫn được giữ.
- **Đổi tab khi đang tải:** không còn hiện nhầm nội dung.
- **Phần chưa lưu giữ lại:** những chương không còn tồn tại bị loại khỏi phần đó.
- **Đăng xuất** khi còn phần chưa lưu thì app hỏi trước.
- **Bảng so sánh:** lớp đang khoá có nhãn "khoá"; dòng tên sách có nền riêng.
- **Thanh "Chưa lưu"** và danh sách lớp bám theo chiều cao thật của đầu trang.
- **Trình đọc màn hình và bàn phím:** trình đọc màn hình chỉ đọc dòng chữ "Chưa lưu", không đọc lại cả thanh; con trỏ bàn phím không mất khi đổi lớp, mở/thu một cuốn hay bấm Chọn hết.
- **Ghi nhớ và câu chữ:** cách xem được nhớ cả khi vào bằng nút ở dòng tài khoản; lớp chưa có chương nào hiện "chưa chọn chương nào".

Các lỗi còn lại của đợt 15:
- Mật khẩu tối đa 200 ký tự, khớp với form đăng nhập.
- Cuốn chỉ còn quyền trên những chương đã mất thì không hiện, và trả 403.
- Thông báo lỗi chỉ giữ tên file, không lộ thư mục của máy chủ.
- Đang xem slide mà bị khoá thì bấm một slide là về màn hình đăng nhập.
- Tài khoản lớp không còn thấy câu chữ dành cho admin.
- Hộp tạo tài khoản và đổi mật khẩu giữ nguyên chữ đã gõ khi server báo lỗi.
