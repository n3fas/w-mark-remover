# Watermark Remover Bot

Telegram бот для удаления водяных знаков с помощью IOPaint (LaMa inpainting).

## Требования

- Python 3.11
- CPU: Intel i5/Ryzen 5+
- RAM: 4-8 GB
- Диск: 500 MB для модели

## Установка

```bash
# Создать venv
uv venv --python 3.11

# Активировать
.\.venv\Scripts\Activate.ps1  # Windows
source .venv/bin/activate     # Linux

# Установить зависимости
uv pip install -r requirements.txt
```
### update 02.02.2026
The watermark removal system has been redesigned. Now the bot recognizes the painted area and cleans it up.