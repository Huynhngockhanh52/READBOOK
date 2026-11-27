# Bước 2: `src/code/utils/` (code dùng chung)

| Module | Nội dung | Thay cho code cũ |
|---|---|---|
| `console.py` | `setUtf8`, `fmtTime`, `fmtChars` | `setUtf8` lặp ở 8 file |
| `fileio.py` | `writeAtomic` (ghi file tạm rồi đổi tên), `fileHash`, `textHash`, `readJson`, `writeJson`, `relName`, `isNewer` | `writeAtomic` / `fileHash` lặp ở 4 file |
| `config.py` | `loadSplit` (đọc `env_split.py` bằng `runpy`), `findGroup`, `pickPlan`, `partSuffix`, `loadEnv` | `loadConfig` / `walkTree` / `findClass` / `pickPlan` của `pdf_split` và `epub_split` |
| `bookdir.py` | `Book`: tên, loại, thư mục làm việc, các khóa chương, `partPath` / `textPath` / `tranPath` / `docxPath`; `openBook` | cách đặt tên file rải ở 6 chỗ |
| `chunk.py` | `packBlocks` (gom đoạn thành khối, `carry=True` giữ heading đi cùng nội dung), `planSess` (gom khối thành phiên dịch), `makeText`, `getParas` | `packParas` (PDF), `packBlocks` (EPUB), `planSess` (en2vi) |
| `llm.py` | Codex / Claude CLI, Gemini API; `QuotaError`; thư mục tạm cho CLI | 3 bản trong `en2vi`, `summary`, `sum2slide` |
| `runlog.py` | `RunLog`: ghi `logs/s<bước>.log`, mỗi chương một dòng, kèm dòng tổng | (mới) |

## Quyết định

- **Import:** các script chạy trực tiếp (`pipeline.py`, `book_task.py`, tools) tự thêm `src/code` vào `sys.path`, rồi import dạng `from utils.config import ...`. Không cần cài project thành package.
- **Đặt tên** theo `.claude/CLAUDE.md`: hàm camelCase, biến snake_case, không quá 15 ký tự, biến vòng lặp ngắn.
- **`packBlocks`:** thay cho cả hai hàm cũ. Khi `carry=False`, kết quả trùng `packParas` cũ; test so 300 bộ dữ liệu ngẫu nhiên.
- **Nhận diện hết quota** (`findQuota`) chỉ xét khi lệnh CLI lỗi, không xét nội dung bản dịch (sách về API có thể chứa chữ "rate limit").
- **`cleanOutput`** chỉ bỏ khối ```` ``` ```` bọc ngoài khi cả câu trả lời là đúng một khối. Bản cũ cắt nhầm khi bản dịch vừa mở đầu vừa kết thúc bằng code.

## Test

`tests/test_chunk.py`, `test_config.py`, `test_llm.py`, `test_runlog.py` dùng `unittest` có sẵn trong Python, không cần pytest.
