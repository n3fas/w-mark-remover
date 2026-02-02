import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

# Токен бота
BOT_TOKEN = os.getenv("BOT_TOKEN")

# Количество пикселей расширения маски
DILATE_ITERATIONS = int(os.getenv("DILATE_ITERATIONS", "10"))

if not BOT_TOKEN:
    raise ValueError("BOT_TOKEN не установлен в .env файле")

# Директории
BASE_DIR = Path(__file__).parent
TEMP_DIR = BASE_DIR / "temp"
TEMP_DIR.mkdir(exist_ok=True)
