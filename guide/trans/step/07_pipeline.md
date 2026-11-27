# Bước 7: `translate/pipeline.py`

> Đã đổi ở [bước 10](10_optimize.md): `-v` chỉ còn xong/chưa; `stepOut`/`stepIn` thay `stepInput`/`cell`.

## Luồng

```
main(argv)
  --init          → suggest() in đoạn config, thoát
  parseSteps      "34" → [3, 4]; chỉ chấp nhận 1-4
  openBook        tra env_split.py → Book (thư mục, khóa chương)
  pickKeys        --part 01,03
  checkInputs     bước đầu tiên được chọn phải có đủ đầu vào, nếu không thì dừng trước khi chạy
  makeOpt         đọc prompt (và env.py nếu dùng gemini) khi có bước 3
  -v              printTable: bảng xong/dở/chưa của 4 bước
  for bước in steps: runStep → RunLog(bước) → split/extract/trans/docx
  hết quota       → quotaNote, thoát 75 (bước 4 vẫn chạy trước đó)
  có lỗi          → thoát 1;  không lỗi → 0
```

- Mỗi bước ghi `logs/s<bước>.log`; `RunLog` là context manager, nên Ctrl+C hay lỗi giữa chừng vẫn ghi được dòng tổng.
- `main(argv, rerun=None)`: `book_task` gọi trực tiếp và truyền lệnh chạy lại của chính nó.
- `--init` (`translate/suggest.py`):
  - PDF lấy bookmark cấp 1; riêng mục `Part …` lấy các chương cấp 2. Trang cuối = trang đầu mục sau − 1.
  - EPUB in spine kèm tên trong mục lục.
  - `makeKey`: `Chapter 3` → `03`, `Appendix B` → `appendix_b`, `Preface` → `preface`.

## Đối chiếu với code cũ

Script đối chiếu chạy code mới trong thư mục gốc tạm (đổi `utils.config.ROOT_DIR`), không ghi vào `data/` thật:

| Sách | Part | Text | DOCX |
|---|---|---|---|
| Prompt_Engineering_for_LLM (PDF, 12 chương) | 12/12 giống (text từng trang) | 12/12 giống byte | 12/12 giống `document.xml` |
| Context_Engineering_with_DSPy (EPUB, 12 chương) | 12/12 giống byte | 12/12 giống byte | 12/12 giống `document.xml` |

`--init` với Prompt_Engineering_for_LLM: trang bắt đầu của 12 phần trùng config viết tay. Với Context_Engineering_with_DSPy: gợi ý `"preface": 5, "01": 6 … "11": 16`, trùng config.

## Thử CLI (thư mục tạm, model giả)

- Chạy lại `--step 12` → 24 dòng `đã có`, thoát 0.
- `--step 2 --part 01,03 --overwrite` → chỉ trích lại 2 chương.
- `--part 99`, `--step 15` → báo lỗi rõ, thoát 1.
- Xóa text chương 06, chạy `--step 34` → dừng ngay: "Chương 06 chưa có text…".
- Hết quota ở chương 05 → 03, 04 dịch xong; 05 dừng; 06–11 `chưa`; bước 4 tạo DOCX cho 03, 04; in thông báo hết quota; thoát 75. Chạy lại → dịch 05–11, tạo DOCX, thoát 0.
