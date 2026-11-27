"""Cấu hình Gemini cho bước dịch (-m gemini).

Sao chép file này thành config/env.py rồi điền API key.
config/env.py không được đưa lên git.
"""

API_GEMINI_KEY = "your-gemini-api-key"

# Model dùng để dịch; code thử lần lượt MODEL_31_PRE, MODEL_35, MODEL.
MODEL = "gemini-2.5-flash"
# MODEL_35 = "gemini-3-flash-preview"
# MODEL_31_PRE = "gemini-3.1-flash-lite-preview"

# Tùy chọn: endpoint riêng nếu không dùng mặc định của Google.
# API_GEMINI_URL = "https://..."
