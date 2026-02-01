FROM python:3.11-slim

# Установить системные зависимости
RUN apt-get update && apt-get install -y \
    git \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Скопировать requirements
COPY requirements.txt .

# Установить PyTorch CPU версию
RUN pip install --no-cache-dir torch torchvision --index-url https://download.pytorch.org/whl/cpu

# Установить остальные зависимости
RUN pip install --no-cache-dir -r requirements.txt

# Скопировать код приложения
COPY bot.py config.py watermark_remover.py ./

# Создать директорию для временных файлов
RUN mkdir -p /app/temp

# Создать непривилегированного пользователя
RUN useradd -m -u 1000 botuser && chown -R botuser:botuser /app
USER botuser

# Запустить бота
CMD ["python", "-u", "bot.py"]
