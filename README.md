# READBOOK

Công cụ dịch sách kỹ thuật tiếng Anh (PDF/EPUB) sang tài liệu Word tiếng Việt, rồi tạo slide bài giảng.
Kèm **web app** chạy trên máy: **Management** (thư viện sách), **Translate** (dịch và đọc theo chương); Slide, Pipeline, Account sắp có. Xem [mục cuối](#web-app-management--translate).

```
BOOKS/Sách (2025).pdf | .epub          --init → data/2025/Sách/book.toml (bảng chương)
  1 tách chương  → data/2025/Sách/trans/part/01.pdf | .xhtml
  2 trích text   → trans/text/01.txt
  3 dịch (AI)    → trans/md/01.md
  4 tạo DOCX     → trans/docx/Sách_01.docx
  (duyệt, đặt vào trans/done/Sách_01.docx), rồi phần slide:
  1 DOCX → MD    → slide/md/01.md (+ img/)
  2 tóm tắt (AI) → slide/sum/01.md
  3 slide (AI)   → slide/section/01.md
  4 PowerPoint   → slide/pptx/Sách_01.pptx
```

- Chạy lại lệnh thì phần đã xong được bỏ qua; chương dịch dở thì được dịch lại cả chương.
- Hết quota: pipeline in thông báo và dừng. Khi quota hồi, chạy lại đúng lệnh đó.
- Mỗi bước ghi log vào `logs/s1.log` … `logs/s4.log` (phần slide: `logs/slide1.log` … `slide4.log`).

## Cài đặt

Yêu cầu: Python 3.12 (Windows), và ít nhất một model để dịch:

| Model (`-m`) | Cần có |
|---|---|
| `codex`, `non-codex` | [Codex CLI](https://github.com/openai/codex) đã đăng nhập |
| `claude`, `non-claude` | [Claude Code](https://claude.com/claude-code) đã đăng nhập |
| `gemini` | API key trong `config/env.py` |

```bash
python -m venv .venv            # hoặc dùng venv sẵn có
.venv\Scripts\activate
python -m pip install -r requirements.txt

copy config\env_split.example.py config\env_split.py
copy config\env.example.py config\env.py      # chỉ cần khi dùng Gemini
```

Tùy chọn: `python -m pip install -r requirements-ocr.txt` (OCR cho PDF scan, `--ocr`), Microsoft Word hoặc LibreOffice (cho `docx2pdf`).

## Chạy nhanh

```bash
# 1. Tạo data/2025/Sách/book.toml với bảng chương gợi ý; xem lại, xoá mục không cần dịch
python src/code/translate/pipeline.py -i "BOOKS/Sách (2025).pdf" --init

# 2. Tách và trích text trước để kiểm tra (không tốn quota)
python src/code/translate/pipeline.py -i "data/2025/Sách" --step 12

# 3. Dịch và tạo DOCX
python src/code/translate/pipeline.py -i "data/2025/Sách" --step 34

# 4. Duyệt DOCX, đặt vào trans/done/, rồi tạo slide (template mặc định base_red)
python src/code/slide/pipeline.py -i "data/2025/Sách" [-t base_blue]

# Hoặc chạy cả cuốn: dịch → chờ duyệt DOCX → slide
python src/code/book_task.py -i "data/2025/Sách"
```

Hướng dẫn chi tiết: [guide/trans/usage.md](guide/trans/usage.md). Tạo slide: [guide/slide/slide.md](guide/slide/slide.md). Cách điền config: [guide/trans/config.md](guide/trans/config.md).

## Cấu trúc thư mục

```
README.md
KAHs_lib.bat       mở web app (python -m app serve)
requirements.txt   (+ requirements-ocr.txt: tùy chọn, cho --ocr; requirements-dev.txt: pytest)
pyproject.toml     cấu hình pytest
config/            env.py, env_split.py (không đưa lên git) + file *.example.py; app.toml (web app)
BOOKS/             sách của thư viện (không đưa lên git); BOOKS/adds/ = sách mới chờ xử lý
data/              management/ (thư viện: database, ảnh bìa, summaries/, paths/) và data/<năm>/<sách>/ (book.toml, trans/, slide/) cho từng cuốn dịch;
                   git chỉ theo dõi các file .md, taxonomy của data/management/
datas/             dữ liệu dịch cũ (data/ cũ, chỉ đọc; chuyển sang data/ bằng src/code/translate/migrate.py)
docs/              tài liệu kỹ thuật (cấu trúc EPUB)
guide/             hướng dẫn theo chức năng; mỗi thư mục có step/ (nhật ký xây dựng), có thể có references/ (đặc tả gốc):
                   management/ (thư viện sách: guide_lib.md, lib_*.md, lib_flow/), trans/ (dịch: usage.md, config.md),
                   slide/ (slide.md), account/, pipeline/ (sắp có); zother/ (nội dung chung, tên file ghi rõ nội dung)
logs/              log từng bước (tự tạo, không đưa lên git); slib.log = tóm tắt sách
tests/             python -m pytest  (app/, management/, translate/, slide/, utils/; web/ = test JS chạy qua Node)
src/
  code/
    app/           web app, phần dùng chung: server FastAPI, tài khoản, database, job, giao diện web/
    management/    thư viện sách (Management): quét sách, tóm tắt, lộ trình, trang Quản trị
    utils/         dùng chung: config, thư mục sách, chia khối, gọi AI, log, khung pipeline (steps.py)
    translate/     pipeline.py; core/ (dịch, DOCX); pdf/, epub/ (tách, trích); ocr/; tools/;
                   workspace.py (data/<năm>/<sách>/book.toml), runqueue.py, service.py, api.py (trang Translate)
    slide/         pipeline.py; docx2md, summary, sum2slide, md2pptx; slidemd (định dạng), layout (template)
    book_task.py   chạy cả cuốn
  instructions/    prompt cho AI (en2vi_prompt.md: tin đầu, en2vi_next.md: phiên sau; book_summary.md, book_path.md: tóm tắt sách và lộ trình học cho Management)
  assets/templates/ template Word (sample.docx); template slide = <tên>.pptx + <tên>.yaml (base_red, base_blue)
```

## Web app: Management + Translate

Mở bằng `KAHs_lib.bat`. Thanh trên cùng (admin) chọn chức năng: **Management**, **Translate**, Slide, Pipeline, Account (ba chức năng sau sắp có). Viewer chỉ thấy Management.

**Translate:** chọn một cuốn trong thư viện, xem lại bảng chương gợi ý, xếp lượt dịch vào hàng đợi (hết quota thì hàng dừng chờ "Chạy tiếp"), duyệt DOCX, đọc từng chương ngay trên web. Hướng dẫn: [guide/trans/translate.md](guide/trans/translate.md).

**Management** xem và quản lý sách trong `BOOKS/`. Mỗi cuốn có cover, lĩnh vực (tối đa 5, cây 3 cấp), tag, summary "Sách nói về" / "Đọc xong, bạn sẽ học được", cấp độ, mục lục và số trang. Ngoài ra có trang Roadmap (sơ đồ cây cả thư viện, lộ trình học có mũi tên "đọc trước → đọc sau") và trang Quản trị để chạy tool ngay trên web.

- **Mở:** double-click `KAHs_lib.bat`, rồi vào `http://127.0.0.1:8765`. Máy khác trong LAN vào bằng `http://<IP>:8765`.
- **Tài khoản:** chỉ `admin` dùng được mọi chức năng. Người khác tự đăng ký và chỉ xem được danh mục, không mở được sách. Tạo hoặc đổi mật khẩu admin: `.venv\Scripts\python -m app set-admin admin`.
- **Summary bằng LLM:** `.venv\Scripts\python -m app summarize` gọi `src/code/utils/llm.py`. Mặc định dùng `claude -p`; có `--model codex` hoặc `--api` (Gemini). Mỗi cuốn được ghi thành một file `data/management/summaries/<tên sách>.md`.
- **Lộ trình học:** `.venv\Scripts\python -m app paths` cho LLM nối các cuốn trong từng nhánh; admin chỉnh tay trên trang Quản trị. Mỗi nhánh một file `data/management/paths/<nhánh>.md`.
- **Sách mới:** chép vào `BOOKS/adds/`, rồi bấm **Xử lý sách mới** (Quản trị) hoặc chạy `.venv\Scripts\python -m app ingest`: tự đặt tên, chống trùng, tóm tắt, gán tag và cấp độ, nối lộ trình.
- **Hướng dẫn:** [guide/management/guide_lib.md](guide/management/guide_lib.md). **Khởi chạy:** [guide/management/lib_start.md](guide/management/lib_start.md). **Trang Quản trị:** [guide/management/lib_admin.md](guide/management/lib_admin.md). **Code từng file, từng bước:** [guide/management/lib_flow/](guide/management/lib_flow/README.md).

