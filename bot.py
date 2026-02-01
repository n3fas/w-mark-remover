import asyncio
from asyncio import Semaphore
import logging
from pathlib import Path
import tempfile

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, FSInputFile
from aiogram.filters import Command

from config import BOT_TOKEN, WATERMARK_WIDTH, WATERMARK_HEIGHT, OFFSET_RIGHT, OFFSET_BOTTOM
from watermark_remover import remove_watermark

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

processing_semaphore = Semaphore(1)  # Только 1 обработка одновременно - защита от перегруза

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    await message.answer(
        "👋 Привет! Отправь мне изображение(можно сразу пачкой), и я удалю водяной знак из правого нижнего угла.\n\n"
        "🖼 Поддерживаются форматы: JPG, PNG, WebP\n"
        "📤 Отправляй как фото или документ\n\n"
        "⚙️ Используется IOPaint (LaMa) на CPU\n"
        "⏱ Обработка: 5-15 секунд\n\n"
        f"📐 Параметры: {WATERMARK_WIDTH}x{WATERMARK_HEIGHT}px, "
        f"отступы {OFFSET_RIGHT}/{OFFSET_BOTTOM}px"
    )


@dp.message(F.photo)
async def handle_photo(message: Message):
    """Обработчик фотографий"""
    status_msg = await message.answer("⏳ Обрабатываю изображение (5-15 сек)...")
    
    try:
        # Получить файл с максимальным разрешением
        photo = message.photo[-1]
        
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = Path(tmpdir) / "input.jpg"
            output_path = Path(tmpdir) / "output.jpg"
            
            # Скачать фото
            await bot.download(photo, destination=input_path)
            logger.info(f"Скачано фото от пользователя {message.from_user.id}")
            
            # Удалить водяной знак
            width, height = remove_watermark(
                input_path, 
                output_path,
                WATERMARK_WIDTH,
                WATERMARK_HEIGHT,
                OFFSET_RIGHT,
                OFFSET_BOTTOM
            )
            logger.info(f"Обработано изображение {width}x{height}")
            
            # Отправить результат
            result_photo = FSInputFile(output_path)
            await message.answer_photo(
                photo=result_photo,
                caption=f"✅ Водяной знак удалён\n📐 Размер: {width}x{height}px"
            )
            
            await status_msg.delete()
            
    except Exception as e:
        logger.error(f"Ошибка при обработке фото: {e}", exc_info=True)
        await status_msg.edit_text(f"❌ Ошибка: {str(e)}")


@dp.message(F.document)
async def handle_document(message: Message):
    """Обработчик документов"""
    document = message.document
    
    if not document.mime_type or not document.mime_type.startswith('image/'):
        await message.answer("❌ Отправьте изображение (JPG, PNG или WebP)")
        return
    
    status_msg = await message.answer("⏳ Обрабатываю изображение (5-15 сек)...")
    
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            ext = Path(document.file_name).suffix if document.file_name else '.jpg'
            input_path = Path(tmpdir) / f"input{ext}"
            output_path = Path(tmpdir) / f"output{ext}"
            
            await bot.download(document, destination=input_path)
            logger.info(f"Скачан документ от пользователя {message.from_user.id}")
            
            width, height = remove_watermark(
                input_path,
                output_path,
                WATERMARK_WIDTH,
                WATERMARK_HEIGHT,
                OFFSET_RIGHT,
                OFFSET_BOTTOM
            )
            logger.info(f"Обработано изображение {width}x{height}")
            
            result_doc = FSInputFile(output_path, filename=f"cleaned_{document.file_name}")
            await message.answer_document(
                document=result_doc,
                caption=f"✅ Водяной знак удалён\n📐 Размер: {width}x{height}px"
            )
            
            await status_msg.delete()
            
    except Exception as e:
        logger.error(f"Ошибка при обработке документа: {e}", exc_info=True)
        await status_msg.edit_text(f"❌ Ошибка: {str(e)}")


async def main():
    """Запуск бота"""
    logger.info("🤖 Бот запущен (IOPaint CPU mode)...")
    logger.info("⚠️  Первая обработка займёт больше времени (загрузка модели)")
    
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, skip_updates=True)


if __name__ == "__main__":
    asyncio.run(main())
