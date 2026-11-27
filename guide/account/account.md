# Trang Account: tài khoản lớp

Mỗi lớp dùng **một tài khoản** do admin tạo. Admin chọn những chương lớp đó được xem. Sinh viên đăng nhập bằng tài
khoản lớp sẽ đọc được bản dịch (Translate → Đọc) và xem được slide (Slide → Xem) của đúng các chương đó. Họ chỉ xem:
không chạy, không sửa, không duyệt được gì. Thiết kế: [step/15_app_account.md](step/15_app_account.md).

## 1. Ba loại tài khoản

| Loại | Tạo bằng cách nào | Thấy gì |
|---|---|---|
| **Admin** | Dòng lệnh `.venv\Scripts\python -m app set-admin admin`. Chỉ có một | Mọi thứ, kể cả trang Account |
| **Lớp** | Admin tạo ở trang Account | Management (danh mục, như viewer). Translate chỉ có Đọc, Slide chỉ có Xem, và chỉ những chương được cấp |
| **Viewer** | Tự bấm **Đăng ký** ở màn hình đăng nhập | Chỉ danh mục ở Management |

## 2. Tạo tài khoản cho một lớp

1. Đăng nhập admin, bấm **Account** trên thanh chức năng.
2. Bấm **+ Tạo tài khoản lớp**.
3. Đặt tên đăng nhập: 3–32 ký tự không dấu, gồm chữ, số và `. _ -`, ví dụ `lop-ai-k45`.
4. Đặt mật khẩu, ít nhất 8 ký tự. Mật khẩu được che sẵn; tick **Hiện mật khẩu** nếu cần xem lại. Nên che khi màn hình đang chiếu lên máy chiếu.
5. Bấm **Tạo**. Tài khoản mới mặc định bật **Đọc** và **Slide**, tắt **Tải PPTX**.

## 3. Cấp chương

Trang Account có hai tab: **Tài khoản** và **Cấp chương**. Bấm nút **Cấp chương** ở dòng của một lớp trong tab Tài khoản thì app chuyển sang tab Cấp chương và chọn sẵn lớp đó. Thiết kế: [step/16_grants_tab.md](step/16_grants_tab.md).

Có hai cách xem, chuyển bằng nút **Theo lớp | So sánh các lớp**:

| Cách xem | Trông thế nào | Dùng khi |
|---|---|---|
| **Theo lớp** | Cột trái là các lớp. Bên phải là sách và chương của lớp đang chọn | Cấp chương cho một lớp |
| **So sánh các lớp** | Mỗi dòng là một chương, mỗi cột là một lớp. Ô ở dòng tên sách tick cả cuốn cho lớp đó | Soát xem lớp nào được xem gì |

Thao tác:
- **Tìm** theo tên sách, tên chương hay khoá chương, gõ không dấu cũng được (ví dụ `gioi thieu`, `scaling`, `03`). Sách có chương khớp tự mở ra và chỉ hiện các chương khớp.
- **Lọc:**
  - **Tất cả**: mọi chương.
  - **Đã cấp**: ở cách xem Theo lớp là chương lớp đang chọn được xem; ở cách xem So sánh là chương có ít nhất một lớp được xem.
  - **Chưa cấp**: ngược lại.
  - Bộ lọc tính cả những ô vừa tick mà chưa lưu.
- **Bấm vào cả dòng** là tick hoặc bỏ tick, không cần nhắm đúng ô vuông.
- **Giữ Shift khi bấm:** tick hoặc bỏ tick mọi chương đang hiện nằm giữa lần bấm trước và lần này, trong cùng một cuốn và cùng một lớp. Ví dụ bấm `01` rồi Shift+bấm `04` thì tick 01, 02, 03, 04.
- **Chọn hết / Bỏ hết** (Theo lớp) và **ô ở dòng tên sách** (So sánh) chỉ áp dụng cho những chương đang hiện sau khi tìm hay lọc.
- **Mở hết / Thu hết** mở hoặc thu mọi cuốn. Cuốn bạn vừa tick vẫn mở khi bạn xoá ô tìm hay bỏ bộ lọc.

Lưu:
- Dòng trên cùng ghi những gì **chưa lưu**, ví dụ "Chưa lưu: lop-ai-k45 (+2 −1), lop-ml-k46 (+1)". Danh sách lớp và đầu cột có dấu `*` khi lớp đó có thay đổi chưa lưu.
- **Lưu** lưu mọi lớp có thay đổi cùng lúc. Nếu một lớp lỗi (ví dụ vừa bị xoá ở tab Tài khoản), các lớp khác vẫn được lưu, còn lớp lỗi giữ phần chưa lưu và app báo tên lớp đó.
- **Bỏ thay đổi** quay về bản đã lưu.
- Đổi lớp, đổi cách xem, sang tab Tài khoản hay sang chức năng khác đều không mất phần đang tick. Đóng hay tải lại trình duyệt, hoặc bấm đăng xuất, khi còn phần chưa lưu thì app hỏi lại.
- Trong lúc đang lưu, hai nút Lưu và Bỏ thay đổi tạm khoá; tick thêm trong lúc đó vẫn được giữ.

Ghi chú:
- Cấp một chương là cho **cả** đọc bản dịch **lẫn** xem slide của chương đó.
- Chương chưa dịch hay chưa có slide vẫn cấp trước được. Có bản dịch hay slide lúc nào thì lớp thấy lúc đó.
- Bản lớp đọc là bản đã duyệt (`done/`). Chương chưa duyệt thì là bản DOCX (`docx/`). Lớp không bao giờ thấy bản dịch thô (`md/`).
- Chương thêm vào `book.toml` sau này phải cấp thêm. Đổi tên thư mục sách thì phải cấp lại (quyền cũ tự biến mất ở lần lưu sau).

## 4. Ba công tắc

| Công tắc | Bật | Tắt |
|---|---|---|
| **Đọc** | Có thẻ Translate, đọc bản dịch các chương được cấp | Không có thẻ Translate |
| **Slide** | Có thẻ Slide, xem PDF và lời giảng các chương được cấp. Luôn có nút **Tải PDF** | Không có thẻ Slide |
| **Tải PPTX** | Có thêm nút **Tải PPTX** trong trang Xem | Không tải được PPTX, kể cả khi tự gõ địa chỉ |

Bấm vào ô là lưu ngay. Sinh viên đang mở app thấy thay đổi sau khi tải lại trang.

## 5. Sau buổi học hay hết khoá học

- **Khoá:** tài khoản không đăng nhập được nữa. Các máy đang mở app bị đưa về màn hình đăng nhập ở lần bấm tiếp theo. Bấm **Mở khoá** thì dùng lại được, quyền và chương được cấp vẫn còn nguyên.
- **Đổi mật khẩu:** các máy đang dùng tài khoản đó đều bị đăng xuất. Dùng khi chuyển tài khoản sang khoá học mới.
- **Xoá:** app hỏi xác nhận trước. Mất cả quyền lẫn chương được cấp, không lấy lại được.
- Viewer tự đăng ký thì chỉ có nút **Xoá**, để dọn tài khoản không dùng.
- Không đổi mật khẩu admin ở trang này được; đổi bằng dòng lệnh `set-admin`.

## 6. Sinh viên thấy gì

Khi lên lớp:
1. Cả lớp vào chung Wi-Fi với máy chạy thư viện.
2. Sinh viên mở `http://<IP máy bạn>:8765` trên laptop. Cách mở thư viện cho mạng LAN và cách xử lý firewall xem [../management/lib_lan.md](../management/lib_lan.md).
3. Đăng nhập bằng tài khoản lớp.

Sau khi đăng nhập:
- Thanh chức năng có Management, Translate (khi bật Đọc), Slide (khi bật Slide). Góc phải hiện nhãn **Lớp**.
- Lần đầu đăng nhập, app mở thẳng Translate (không được đọc thì mở Slide). Từ lần sau, app mở lại thẻ dùng lần trước.
- **Translate:** chỉ những cuốn được cấp. Bấm một cuốn là vào thẳng trang đọc, có chế độ Tiếng Việt và Song ngữ. Mục lục chỉ có các chương được cấp; chương chưa có bản đọc hiện mờ.
- **Slide:** PDF của chương, cạnh đó là danh sách slide kèm lời giảng. Có Tải PDF, Mở PDF tab mới, và Tải PPTX khi được bật.
- Không có thẻ Xử lý, hàng đợi, nút Duyệt, Xuất PDF hay Mở thư mục.
- Server kiểm tra quyền ở mọi API, nên tự gõ địa chỉ cũng không xem được chương chưa cấp.

Chỉ hỗ trợ laptop. Trên điện thoại, trình duyệt thường không hiện được PDF nhúng trong trang; khi đó dùng **Mở PDF tab mới**.
