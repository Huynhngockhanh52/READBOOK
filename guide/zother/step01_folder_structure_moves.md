# Bước 1: Cây thư mục

## Di chuyển (dùng `git mv` để giữ lịch sử)

| Cũ | Mới |
|---|---|
| `instruction/` | `src/instructions/` |
| `sample/` | `src/assets/templates/` |
| `_prompt/` | `guide/references/` |
| `main/slide_create/` | `src/code/slide/` |
| `main/readbook/utils/docx2pdf.py`, `merge_pdf.py` | `src/code/translate/tools/` (ở bước 8) |

Đã xóa: `_history/` (code cũ hơn nữa), `main/code/` (notebook). `main/` bị xóa ở bước 8, sau khi code mới chạy đúng.

## Sửa đường dẫn cũ

Dùng một script thay chuỗi, áp dụng cho `guide/references/**/*.md`, `docs/epub_architecture.md`, `src/code/slide/conf/base_book.yaml` và `src/instructions/en2vi_prompt.md`. Thứ tự thay từ cụ thể đến chung để không thay chồng:

- `READBOOK/main/slide_create/` → `READBOOK/src/code/slide/`
- `READBOOK/instruction/` → `READBOOK/src/instructions/`; `READBOOK/sample/` → `READBOOK/src/assets/templates/`
- `slide_create/conf/base_book.yaml`, `slide_create/pipeline.py` → `src/code/slide/...`
- `main/en2vi.py`, `main.en2vi.py` → `src/code/translate/core/en2vi.py`; tương tự cho `md2docx.py`
- `sample/sample.docx` → `src/assets/templates/sample.docx`; `instruction/en2vi_prompt.md` → `src/instructions/en2vi_prompt.md`
- Trong docs, lệnh `epub_split.py --list-spine` → `pipeline.py ... --init`

Code slide: `getRoot()` đổi `parents[2]` → `parents[3]`; `"instruction"` → `"src"/"instructions"`; `"sample"` → `"src"/"assets"/"templates"`.

## Sửa khác

- Prompt dịch có lẫn từ tiếng Đức: "Giữ möglichst tương ứng cấu trúc" → "Giữ tối đa sự tương ứng về cấu trúc".
- `.claude/CLAUDE.md`: xóa hai đoạn thừa ở cuối file (đoạn hỏi "Gõ `yes`…").
- `.gitignore`: trước đây bỏ cả `config/`; giờ chỉ bỏ `config/env.py` và `config/env_split.py` để các file mẫu được đưa lên git. Thêm `logs/`.
- Thêm `config/env.example.py` và `config/env_split.example.py`.
- `requirements.txt` riêng cho project: thêm `mistune`, `PyYAML`, `pillow`; bỏ `tqdm` (code mới không dùng), `pathlib` (đã có sẵn trong Python 3). Phiên bản lấy theo venv đang chạy.
