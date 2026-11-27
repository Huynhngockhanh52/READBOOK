"""Cấu hình tách chương và phân loại sách cho pipeline dịch.

Sao chép file này thành config/env_split.py rồi điền sách của bạn.
config/env_split.py không được đưa lên git.

- Tên sách = tên file trong data/ROOT/ (không có đuôi), phân biệt hoa/thường.
- Khóa của mỗi chương (vd "01", "preface") trở thành hậu tố tên file:
  Book_01.pdf -> Book_01_text.txt -> Book_01_vi.md -> Book_01.docx
- Gợi ý nhanh: python src/code/translate/pipeline.py -i data/ROOT/<sách> --init
"""

# PDF: (trang đầu, trang cuối), đánh số từ 1, lấy cả hai đầu.
pdf_splits = {
    "Example_Book": {
        "preface": (11, 14),
        "01": (19, 31),
        "02": (33, 61),
    },
}

# EPUB: vị trí trong spine (đánh số từ 1), một số hoặc (đầu, cuối).
# Đây không phải số trang; xem danh sách spine bằng --init.
epub_splits = {
    "Example_Epub": {
        "preface": 5,
        "01": 6,
        "02": (7, 8),
    },
}

# Nhóm thư mục trong data/. dict = nhóm con, list = danh sách sách.
# Example_Book -> data/LLM/PROMPT/Example_Book/
classification = {
    "LLM": {
        "PROMPT": ["Example_Book"],
    },
    "PROGRAMMING": ["Example_Epub"],
}
