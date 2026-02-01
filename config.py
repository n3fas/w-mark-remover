import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Токен бота
BOT_TOKEN = str(os.getenv("BOT_TOKEN"))

# Параметры водяного знака
WATERMARK_WIDTH = int(os.getenv("WATERMARK_WIDTH", "230"))
WATERMARK_HEIGHT = int(os.getenv("WATERMARK_HEIGHT", "110"))
OFFSET_RIGHT = int(os.getenv("OFFSET_RIGHT", "5"))
OFFSET_BOTTOM = int(os.getenv("OFFSET_BOTTOM", "5"))

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не установлен в .env файле")

# Директории
BASE_DIR = Path(__file__).parent
TEMP_DIR = BASE_DIR / "temp"
TEMP_DIR.mkdir(exist_ok=True)
