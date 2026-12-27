from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
MAX_FILE_BYTES = 50 * 1024 * 1024
# أكبر ناتج مسموح بعد التكبير، لمنع استهلاك الذاكرة بالكامل.
MAX_OUTPUT_PIXELS = 200_000_000
# 0-9: الضغط بدون فقد في كل المستويات؛ القيمة الأقل أسرع والملف أكبر قليلًا.
PNG_COMPRESS_LEVEL = 3
THUMB_SIZE = (440, 440)
THUMB_DIR = OUTPUT_DIR / "thumbs"
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
for folder in (UPLOAD_DIR, OUTPUT_DIR, THUMB_DIR):
    folder.mkdir(parents=True, exist_ok=True)
