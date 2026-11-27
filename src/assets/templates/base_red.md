# base_red.pptx: hướng dẫn đưa nội dung vào template

Tài liệu này mô tả template `base_red.pptx` để người và code (sau này là bước tạo slide tự động) đưa nội dung vào đúng chỗ. Mọi số liệu dưới đây đo trực tiếp trên file bằng PowerPoint.

## 1. Tổng quan

| Mục | Giá trị |
|---|---|
| Khổ slide | 16:9, 13,333 × 7,5 inch |
| Slide master | `BASE_RED`, có 14 layout (xem mục 3) |
| Slide có sẵn | 2 slide "Thư viện icon" để copy icon. **Code phải xóa trước khi dựng** (mục 4.1) |
| Font | Tiêu đề **Nunito Black** (font theme "Headings"), nội dung **Times New Roman** (theme "Body"), số thứ tự **Fry Pro**, chân trang **Calibri** đậm |
| Màu theme | `dk1 #2A1A12` chữ chính · `lt2 #FFF9F0` nền kem · `accent1 #A3121A` đỏ · `accent2 #F3C960` vàng · `accent3 #B9822A` vàng đồng · `accent5 #6B5644` chữ phụ |

Toàn bộ thiết kế (nền, thẻ kem, dải tiêu đề, huy hiệu trống đồng, số trang, kiểu chữ từng cấp) nằm trong Slide Master. Code **chỉ điền chữ và ảnh vào placeholder**, không vẽ thêm hình, không đặt font, cỡ chữ hay màu.

Số trang là trường tự động gắn trên master, nên code không cần điền.

## 2. Quy tắc khi đưa nội dung

1. **Chọn layout theo tên**, khớp chính xác tên trong bảng mục 3.
2. **Điền theo tên ô** (`TITLE`, `TXT1`, …). Slide mới tạo bằng python-pptx không giữ tên ô của layout, nên phải ghép ô trên slide với ô của layout qua `idx` (hàm `holders` ở mục 4).
3. **Chỉ điền chữ** (run text, in đậm/nghiêng nếu cần). Không gán `font.name`, `font.size` hay `color`; định dạng đã kế thừa từ layout.
4. **Gạch đầu dòng**: mỗi ý là một đoạn (paragraph). Ô nội dung mặc định có bullet `•` ở cấp 0. Dòng tiêu đề nhóm (in đậm, không bullet) thì thêm `buNone`. Ý con thì đặt `paragraph.level = 1`.
5. **Ô không dùng thì xóa placeholder.** Ô mục lục có nền bo góc và huy hiệu vàng, để trống vẫn hiện thành ô rỗng. Ví dụ dùng `01.tbcontent` cho 2 mục thì phải xóa `TXT7`…`TXT12`.
6. **Ảnh phải vừa khung, không cắt.** `insert_picture` của python-pptx mặc định cắt ảnh cho đầy ô. Sau khi chèn, bỏ crop, co ảnh vừa khung và căn giữa (hàm `fillImage`).
7. **Chân trang `TXT_FOOT`**: điền `"<Tên sách> · <Tên chương>"` cho mọi slide có ô này.
8. **Không nhồi chữ.** Vượt sức chứa ở mục 3 thì chia thành nhiều slide; không thu nhỏ chữ.
9. **Ghi chú người nói** (script) ghi vào speaker notes của slide.

## 3. Danh mục layout

Cách đọc cột **Sức chứa**: `ký tự/dòng × số dòng`. Số dòng là số đoạn một dòng (gạch đầu dòng ngắn) vừa trong ô, đã tính khoảng cách giữa các đoạn. Đoạn dài xuống dòng sẽ chiếm thêm dòng. Số ký tự đo với câu tiếng Việt bình thường.

### Mở đầu, chuyển mục, kết thúc (nền đỏ)

| Layout | Dùng khi | Ô · cỡ chữ · sức chứa |
|---|---|---|
| `Background` | Slide đầu mỗi chương | `TITLE` tên sách · 44 · 21×3 <br> `TXT_CHAPTER` tên chương · 22 · 40×2 |
| `02.h1` | Bắt đầu một mục lớn | `TXT1` số mục, ví dụ `02` · Fry Pro 130 · 3 ký tự <br> `TITLE` tên mục · 44 · 21×3 |
| `08.theend` | Kết thúc, lời cảm ơn | `TITLE` · 54 · 17×2 <br> `TXT1` · 24 · 49×2 |
| `08.theend2` | Kết thúc bằng một thông điệp | `TITLE` · 44 · 29×3 <br> `SUBTITLE` · 24 · 66×2 |

Logo, tên học viện, người trình bày, ảnh bìa, hoa văn trống đồng và icon là chữ hoặc hình tĩnh trong layout. Muốn sửa thì vào Master View; code không động tới.

### Mục lục (thẻ kem, dải tiêu đề ghi sẵn "Nội dung")

| Layout | Dùng khi | Ô · cỡ chữ · sức chứa |
|---|---|---|
| `01.tbcontent` | Nhóm 4 mục (lưới 2×2) | `TITLE` tên chương, tùy chọn · 20 · 79×1 <br> Mỗi mục 3 ô liên tiếp: số · tên · mô tả <br> `TXT1/4/7/10` số `01` · Fry Pro 21 · 3 ký tự <br> `TXT2/5/8/11` tên mục · 19 · 29×2 <br> `TXT3/6/9/12` mô tả, chính là ô bo góc · 17 · 35×3 |
| `01.tbcontent2` | Nhóm 3 mục (3 cột) | `TITLE` tùy chọn · 20 · 79×1 <br> `TXT1/4/7` số · Fry Pro 24 · 3 ký tự <br> `TXT2/5/8` tên mục · 20 · 17×3 <br> `TXT3/6/9` mô tả, chính là ô bo góc · 17 · 24×6 |

Chia mục lục: ưu tiên nhóm 4 rồi nhóm 3 (5 → 3+2, 6 → 3+3, 7 → 4+3, 8 → 4+4, 9 → 3+3+3). Khi dư ô (ví dụ 2 mục trên `01.tbcontent`), xóa cả 3 ô của mỗi mục thừa.

### Nội dung (thẻ kem, tiêu đề trên dải đỏ)

Mọi layout trong nhóm này đều có `TITLE` (trên dải đỏ, 26pt, 58×2) và `TXT_FOOT` (chân trang, Calibri 10,5 đậm, 150×1).

| Layout | Dùng khi | Ô nội dung · cỡ chữ · sức chứa |
|---|---|---|
| `03.main_def` | Mục có mục con | `SUBTITLE` tên mục con · 20 · 79×1 <br> `TXT1` · 20 · 95×9 |
| `03.main_non_subtitle` | Mục không có mục con | `TXT1` · 20 · 95×10 |
| `04.main2col` | Hai nhóm ý, so sánh | `SUBTITLE` tùy chọn · 20 · 79×1 <br> `TXT1` cột trái · 18 · 45×11 <br> `TXT2` cột phải · 18 · 45×11 |
| `05.main_img` | Chữ trái, ảnh phải | `SUBTITLE` tùy chọn <br> `TXT1` · 19 · 40×10 <br> `IMG1` ảnh, khung 6,03 × 4,56 inch |
| `05.main_img2` | Ảnh lớn trái, chữ phải (hợp ảnh dọc lẫn ngang) | `SUBTITLE` tùy chọn <br> `IMG1` ảnh, khung 6,50 × 4,56 inch <br> `TXT1` · 18 · 40×10 |
| `06.thamkhao` | Tài liệu tham khảo | `TXT1` · 17 · 111×13 |
| `06.thamkhao2` | Danh sách tham khảo dài (2 cột chữ) | `TXT1` · 17 · 49×26 (tự chảy sang cột 2) |
| `Title only` | Slide tự bố trí | Chỉ có `TITLE` và `TXT_FOOT` |

Gợi ý chọn layout: một nhóm ý dùng `03.*`; hai nhóm song song dùng `04.main2col` (dòng đầu mỗi cột là tên nhóm, in đậm, không bullet); có hình minh họa dùng `05.*`.

## 4. Mã mẫu (python-pptx)

Đặt tên theo quy ước của dự án: hàm camelCase, biến snake_case, không quá 15 ký tự.

```python
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.oxml.ns import qn
from pptx.shapes.placeholder import PlaceholderPicture

TEMPLATE = Path("src/assets/templates/base_red.pptx")


def openTpl(path=TEMPLATE):
    """Mở template và xóa 2 slide thư viện icon có sẵn."""
    prs = Presentation(str(path))
    for sid in list(prs.slides._sldIdLst):
        prs.part.drop_rel(sid.rId)
        prs.slides._sldIdLst.remove(sid)
    return prs


def layoutOf(prs, name):
    for lay in prs.slide_layouts:
        if lay.name == name:
            return lay
    raise KeyError(f"Template không có layout {name!r}")


def holders(slide):
    """Tên ô (theo layout) -> placeholder trên slide, ghép qua idx."""
    by_idx = {p.placeholder_format.idx: p.name for p in slide.slide_layout.placeholders}
    return {by_idx[p.placeholder_format.idx]: p for p in slide.placeholders}


def fillText(ph, items):
    """items: chuỗi, hoặc list (text, level, kind); kind 'b' gạch đầu dòng, 'h' dòng đậm, '' thường."""
    if isinstance(items, str):
        items = [(items, 0, "")]
    tf = ph.text_frame
    tf.clear()
    for k, (text, level, kind) in enumerate(items):
        para = tf.paragraphs[0] if k == 0 else tf.add_paragraph()
        para.level = level
        if kind != "b":
            ppr = para._p.get_or_add_pPr()
            ppr.insert(0, ppr.makeelement(qn("a:buNone"), {}))
        run = para.add_run()
        run.text = text
        if kind == "h":
            run.font.bold = True


def fillImage(ph, path):
    """Chèn ảnh vừa khung (không cắt) và căn giữa trong ô ảnh."""
    left, top, box_w, box_h = ph.left, ph.top, ph.width, ph.height
    pic = ph.insert_picture(str(path))
    with Image.open(path) as img:
        ratio = img.width / img.height
    if box_w / box_h < ratio:
        width, height = box_w, int(box_w / ratio)
    else:
        width, height = int(box_h * ratio), box_h
    pic.crop_left = pic.crop_right = pic.crop_top = pic.crop_bottom = 0
    pic.left, pic.top = left + (box_w - width) // 2, top + (box_h - height) // 2
    pic.width, pic.height = width, height


def dropEmpty(slide):
    """Xóa ô không dùng (ô mục lục thừa, phụ đề trống, ô ảnh trống)."""
    for ph in list(slide.placeholders):
        if isinstance(ph, PlaceholderPicture):
            continue
        if ph.has_text_frame and not ph.text_frame.text.strip():
            ph._element.getparent().remove(ph._element)


def addSlide(prs, layout, fields, foot="", notes=""):
    """fields: {tên ô: chuỗi | list item | Path ảnh}."""
    slide = prs.slides.add_slide(layoutOf(prs, layout))
    phs = holders(slide)
    for name, value in fields.items():
        if name not in phs:
            raise KeyError(f"Layout {layout!r} không có ô {name!r}")
        if isinstance(value, Path):
            fillImage(phs[name], value)
        else:
            fillText(phs[name], value)
    if foot and "TXT_FOOT" in phs:
        fillText(phs["TXT_FOOT"], foot)
    if notes:
        slide.notes_slide.notes_text_frame.text = notes
    dropEmpty(slide)
    return slide
```

Ví dụ dùng:

```python
B = lambda text, level=0: (text, level, "b")   # gạch đầu dòng
H = lambda text: (text, 0, "h")                # dòng tên nhóm, in đậm

prs = openTpl()
foot = "Prompt Engineering for LLMs · Introduction to Prompt Engineering"
addSlide(prs, "Background", {"TITLE": "Prompt Engineering for LLMs",
                             "TXT_CHAPTER": "Introduction to Prompt Engineering"})
addSlide(prs, "01.tbcontent", {
    "TXT1": "01", "TXT2": "Định hướng cuốn sách", "TXT3": "Đối tượng và lộ trình học",
    "TXT4": "02", "TXT5": "Thuật ngữ nền tảng", "TXT6": "Khái niệm về LLM",
}, foot=foot)                                   # chỉ 2 mục: TXT7…TXT12 tự bị xóa
addSlide(prs, "04.main2col", {
    "TITLE": "Các thuật ngữ sử dụng",
    "TXT1": [H("Tương tác với mô hình"), B("Prompt: văn bản đầu vào"), B("Token", 0)],
    "TXT2": [H("Huấn luyện"), B("Pre-training"), B("Ví dụ: few-shot", 1)],
}, foot=foot, notes="Lời giảng cho slide này.")
addSlide(prs, "05.main_img", {"TITLE": "Kiến trúc seq2seq", "TXT1": [B("Encoder → Decoder")],
                              "IMG1": Path("data/.../img/01.3.jpg")}, foot=foot)
prs.save("out.pptx")
```

Các hàm trên đã có trong bước 4 của pipeline slide (`src/code/slide/md2pptx.py`). Danh sách layout và sức chứa cho AI nằm trong `base_red.yaml`, cạnh file này.

Dữ liệu đầu vào giữ định dạng Markdown hiện tại của bước tóm tắt (`slide/section/*_slide.md`):

```markdown
## SLIDE 4. 04.main2col

**Script:** Lời giảng cho slide (vào speaker notes).

### TITLE

Cuốn sách này dành cho ai?

### TXT1

**Đối tượng chính**
- Kỹ sư xây dựng sản phẩm phần mềm
- Nhà phát triển ứng dụng nội bộ

### TXT2

**Kiến thức đầu vào**
- Biết lập trình và sử dụng API
```

## 5. Kiểm tra sau khi dựng

- **Tràn chữ:** python-pptx không biết chữ có tràn hay không. Muốn chắc chắn thì mở file bằng PowerPoint (COM trên Windows). Với mỗi shape có chữ, so `TextFrame2.TextRange.BoundHeight + MarginTop + MarginBottom` với `Shape.Height`; lớn hơn nghĩa là tràn. Với các ngưỡng ở mục 3, nội dung bình thường sẽ không tràn.
- **Ô trống còn sót:** sau `dropEmpty` không còn placeholder rỗng nào.
- **Số slide:** không còn 2 slide "Thư viện icon".

## 6. Chỉnh template trong Master View

- Mở **View › Slide Master**. Master `BASE_RED` chứa khung chung của slide nội dung: thẻ kem, dải tiêu đề, huy hiệu trống đồng, số trang. Mỗi layout bên dưới là một kiểu slide.
- **Không đổi tên layout và tên ô.** Code tìm theo tên. Xem và đổi tên ở **Home › Arrange › Selection Pane** (Alt+F10). Nếu xóa rồi tạo lại một ô, phải đặt lại đúng tên cũ.
- **Đổi màu toàn bộ:** **Slide Master › Colors**. Mọi hình và chữ dùng màu theme, nên đổi bảng màu là cả template đổi theo.
- **Đổi font:** **Slide Master › Fonts** (Headings/Body). Riêng số thứ tự (Fry Pro) và chân trang (Calibri) đặt trực tiếp trong layout.
- **Thêm icon chìm:** chọn layout → **Insert › Pictures/Icons** → đặt vị trí → chuột phải **Send to Back** → chỉnh màu nhạt (ví dụ `#ECDFC7` trên nền kem). Icon sẽ hiện trên mọi slide dùng layout đó; code không cần biết.
- **Thư viện icon** (2 slide đầu file): 24 icon SVG thuộc 3 nhóm công nghệ & AI, an ninh, lịch sử & tri thức. Bản đỏ dùng cho nền sáng, bản vàng cho nền tối. Chọn icon rồi Ctrl+C để dán sang slide khác; đổi màu bằng **Graphics Format › Graphics Fill / Outline**.

## 7. Lưu ý

- **Font nhúng:** Nunito Black, Times New Roman và Calibri đã nhúng trong file. **Fry Pro là font OTF dạng CFF nên PowerPoint không nhúng được**; máy chưa cài Fry Pro sẽ hiện số mục lục bằng font thay thế.
- **Dung lượng:** file khoảng 7 MB, do font nhúng, ảnh bìa, hoa văn trống đồng và icon SVG (mỗi icon kèm một ảnh PNG dự phòng).
- **Template khác:** `base_blue.pptx` (giao diện xanh lục của `base_book.pptx` cũ) có cùng 14 layout và tên ô, cũng có `TXT_FOOT`. Chọn bằng `-t base_blue`; sức chứa riêng nằm trong `base_blue.yaml`.
