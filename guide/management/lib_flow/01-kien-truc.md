# 1. Kiến trúc tổng thể

![Kiến trúc 5 tầng](images/so-do/01-kien-truc.svg)

App chạy hoàn toàn trên máy bạn và gồm hai nửa:

- **Máy chủ Python** (`src/code/app/` + `src/code/management/`): đọc thư mục sách, lưu dữ liệu vào SQLite, trả dữ liệu qua HTTP.
- **Giao diện web** (`web/`): HTML, CSS và JavaScript chạy trong trình duyệt, gọi máy chủ để lấy và lưu dữ liệu.

Hai nửa nói chuyện qua địa chỉ `http://127.0.0.1:8765`. Đây là địa chỉ nội bộ, máy khác trong mạng không vào được.

## Năm tầng và luật "chỉ gọi tầng dưới"

| Tầng | Thư mục | Được phép làm | Không được làm |
|------|---------|---------------|----------------|
| Trình duyệt | `web/` | vẽ giao diện, gọi `/api/...` | đọc file, đụng SQLite |
| API | `src/code/app/api/` | nhận HTTP, kiểm tra dữ liệu vào, gọi nghiệp vụ | viết SQL |
| Nghiệp vụ | `src/code/management/services/` | các quy tắc của app: quét sách, tạo bìa, gợi ý lĩnh vực, sửa sách | biết gì về HTTP |
| Truy cập dữ liệu | `src/code/management/repositories/`, `src/code/app/db/` | mọi câu SQL | chứa quy tắc nghiệp vụ |
| Lưu trữ | `data/management/`, `READBOOK\BOOKS` | file trên đĩa | |

Nhờ luật này, khi cần sửa thì biết ngay phải tìm ở đâu:
- Đổi cách lưu dữ liệu → chỉ sửa `repositories/`.
- Đổi quy tắc, ví dụ giới hạn số lĩnh vực → `config.py` và `services/`.
- Đổi giao diện → chỉ sửa `web/`.

## Bản đồ file

Module nằm trong project READBOOK và dùng chung `.venv`, `requirements.txt`, `tests/`, `guide/`, `config/` và `src/code/utils/` với phần dịch sách.

```
READBOOK/
├── KAHs_lib.bat                 double-click: tạo .venv nếu thiếu, rồi chạy "python -m app serve"
├── requirements.txt             chung: pymupdf, fastapi, uvicorn (+ thư viện của phần dịch sách)
├── requirements-dev.txt         pytest, httpx
├── pyproject.toml               cấu hình pytest cho cả project
├── config/app.toml          thư mục sách, host (LAN), port
├── BOOKS/                       sách PDF/EPUB (git bỏ qua); BOOKS/adds/ = inbox sách mới
├── src/
│   ├── code/utils/llm.py        gọi Claude/Codex CLI, Gemini API (dùng lại, không sửa)
│   ├── code/utils/runlog.py     ghi log từng lần chạy (dùng lại)
│   └── instructions/book_summary.md   prompt tóm tắt sách
├── data/management/             dữ liệu Management: library.db, covers/, summaries/, paths/, taxonomy.txt
├── src/code/app/                ── PHẦN DÙNG CHUNG (server, tài khoản, database, job, web) ──
│   ├── __main__.py              "python -m app"
│   ├── cli.py                   serve, sync, summarize, paths, ingest, set-admin, import-meta, export-meta, retaxonomy
│   ├── config.py                đọc config/app.toml; giới hạn 5 lĩnh vực / 3 cấp, cấp độ, status
│   ├── errors.py                NotFound, InvalidInput, Unauthorized, Forbidden
│   ├── db/                      schema.sql + migrate_002..009.sql, connection.py: connect(), migrate(), transaction()
│   ├── repositories/users.py    tài khoản, phiên đăng nhập
│   ├── services/                auth.py (mật khẩu, phiên), jobs.py (JobRunner chạy công cụ nền), opener.py (mở file)
│   ├── api/
│   │   ├── app.py               create_app(): middleware, xử lý lỗi, gắn router của từng chức năng, phục vụ web/
│   │   ├── deps.py              needUser / needAdmin, kết nối database mỗi request, cookie phiên
│   │   └── auth.py              /api/auth/* (đăng ký, đăng nhập, đăng xuất, tôi là ai)
├── src/code/management/         ── MANAGEMENT (thư viện sách) ──
│   ├── api.py                   /api/library, /api/books/..., /api/admin/..., /covers/...
│   ├── schemas.py               dữ liệu vào/ra (Pydantic)
│   ├── tools.py                 4 công cụ của trang Quản trị (quét lại, sách mới, tóm tắt, lộ trình)
│   ├── repositories/            mọi câu SQL: books.py, fields.py, links.py, custom_paths.py
│   ├── services/
│   │   ├── startup.py           prepare(): chạy mỗi lần start / Rescan
│   │   ├── scanner.py           đồng bộ BOOKS/ với database
│   │   ├── covers.py            tạo cover
│   │   ├── toc.py               đọc mục lục + số trang
│   │   ├── naming.py            tách "Tên (năm) nhãn" từ tên file
│   │   ├── origins.py           đọc log lịch sử để biết thư mục gốc của file
│   │   ├── taxonomy.py          nạp cây lĩnh vực từ data/management/taxonomy.txt (có dòng [nhóm])
│   │   ├── retaxonomy.py        chuyển cả thư viện sang cây lĩnh vực mới (lệnh retaxonomy)
│   │   ├── workspace.py         lộ trình riêng; đọc/ghi data/management/paths/custom/*.md
│   │   ├── classifier.py        gợi ý lĩnh vực theo tên sách
│   │   ├── summary.py           tóm tắt bằng LLM; đọc/ghi data/management/summaries/*.md
│   │   ├── paths.py, ingest.py, metadata.py, books.py
├── src/code/translate/          ── TRANSLATE ── (guide/trans/)
├── src/code/app/web/            ── GIAO DIỆN ──
│   │   ├── index.html, css/app.css, fonts/
│   │   └── js/  main.js, store.js, api.js, utils.js, fieldStyle.js
│   │       └── components/      auth, tabs, hero, toolbar, results, detail, fieldPicker, roadmap,
│   │                            pathGraph (sơ đồ), pathBoard (bảng kéo thả), admin
│   └── data/
│       ├── taxonomy.txt         cây lĩnh vực (sửa tay được)
│       ├── taxonomy_map.txt     đối chiếu lĩnh vực cũ -> mới cho lệnh retaxonomy
│       ├── paths/*.md           lộ trình theo nhánh; paths/custom/*.md: lộ trình riêng
│       ├── summaries/*.md       mỗi cuốn một file summary (nguồn của nội dung, đưa lên git)
│       ├── history/             log từ đợt dọn thư viện cũ
│       ├── library.db           database (tự tạo, git bỏ qua)
│       └── covers/              ảnh cover (tự tạo, git bỏ qua)
├── tests/management/                   test của module (python -m pytest)
├── logs/slib.log                log các lần chạy summarize
└── guide/
    ├── guide_lib.md             hướng dẫn sử dụng
    └── lib_flow/                tài liệu bạn đang đọc
```

## Công nghệ và lý do chọn

| Phần | Chọn | Vì sao |
|------|------|--------|
| Máy chủ | FastAPI + uvicorn | Phổ biến, tự kiểm tra dữ liệu vào, tự sinh tài liệu API ở `/api/docs`. |
| Cơ sở dữ liệu | SQLite (có sẵn trong Python) | Một file duy nhất, không cần cài máy chủ CSDL, hợp với quan hệ nhiều–nhiều (sách ↔ lĩnh vực). |
| Đọc PDF/EPUB | PyMuPDF | Vẽ trang đầu thành ảnh bìa, đếm trang, kiểm tra bản scan. |
| Giao diện | JavaScript thuần, chia module ES | Không cần bước build hay Node; mở là chạy. |
| Tóm tắt | `src/code/utils/llm.py` của READBOOK | Dùng lại code gọi Claude/Codex CLI và Gemini API đã chạy ổn, không viết lại. |
| Font | Be Vietnam Pro + JetBrains Mono, đóng gói trong `web/fonts` | Be Vietnam Pro được thiết kế cho tiếng Việt; file font nằm sẵn trong app nên chạy offline. |
