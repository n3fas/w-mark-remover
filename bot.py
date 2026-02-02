import asyncio
import logging
from pathlib import Path
import tempfile

from aiogram import Bot, Dispatcher, F
from aiogram.types import Message, FSInputFile
from aiogram.filters import Command

from config import BOT_TOKEN, DILATE_ITERATIONS
from watermark_remover import remove_watermark

# Настройка логирования
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Инициализация бота и диспетчера
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()


@dp.message(Command("start"))
async def cmd_start(message: Message):
    """Обработчик команды /start"""
    await message.answer(
        "🎨 <b>Smart Watermark Remover</b>\n\n"
        "Удаляю любые объекты с изображений с помощью ИИ.\n\n"
        "📤 <b>Как использовать:</b>\n"
        "1. Открой изображение в любом редакторе\n"
        "2. Выдели область для удаления контрастным цветом:\n"
        "   🔴 Красный | 🟢 Зеленый | 🔵 Синий\n"
        "   🟡 Желтый | 🟣 Пурпурный | 🔷 Циан\n"
        "3. Сохрани и отправь мне\n"
        "4. Получи чистое изображение за 10-15 сек\n\n"
        "💡 <b>Примеры выделения:</b>\n"
        "• Закрась водяной знак красным\n"
        "• Обведи объект зеленым\n"
        "• Заштрихуй ненужную область\n\n"
        "⚙️ Технология: IOPaint (LaMa inpainting)\n\n"
        "Жду изображение с выделением! 🚀",
        parse_mode="HTML"
    )


@dp.message(Command("help"))
async def cmd_help(message: Message):
    """Помощь"""
    await message.answer(
        "🆘 <b>Справка</b>\n\n"
        "<b>Какие цвета использовать для выделения?</b>\n"
        "🔴 Красный: #FF0000\n"
        "🟢 Зеленый: #00FF00\n"
        "🔵 Синий: #0000FF\n"
        "🟡 Желтый: #FFFF00\n"
        "🟣 Пурпурный: #FF00FF\n"
        "🔷 Циан: #00FFFF\n\n"
        "<b>Чем выделять?</b>\n"
        "• Paint / Paint.NET\n"
        "• Photoshop / GIMP\n"
        "• Любой редактор на телефоне\n"
        "• Даже MS Word работает!\n\n"
        "<b>Советы:</b>\n"
        "• Выделяй чуть шире объекта\n"
        "• Можно выделить несколько областей\n"
        "• Чем ярче цвет — тем лучше\n"
        "• Отправляй как документ для качества",
        parse_mode="HTML"
    )


@dp.message(F.photo)
async def handle_photo(message: Message):
    """Обработчик фотографий"""
    status_msg = await message.answer(
        "⏳ Анализирую изображение и ищу выделенные области..."
    )
    
    try:
        photo = message.photo[-1]
        
        with tempfile.TemporaryDirectory() as tmpdir:
            input_path = Path(tmpdir) / "input.jpg"
            output_path = Path(tmpdir) / "output.jpg"
            
            await bot.download(photo, destination=input_path)
            logger.info(f"Скачано фото от пользователя {message.from_user.id}")
            
            await status_msg.edit_text("🔍 Детектирую выделенные области...")
            
            # Удалить выделенные области
            width, height, mask_pixels = remove_watermark(
                input_path, 
                output_path,
                DILATE_ITERATIONS
            )
            
            mask_percent = (mask_pixels / (width * height)) * 100
            logger.info(
                f"Обработано {width}x{height}, "
                f"маска: {mask_pixels} пикселей ({mask_percent:.1f}%)"
            )
            
            await status_msg.edit_text("🎨 Применяю inpainting...")
            
            # Отправить результат
            result_photo = FSInputFile(output_path)
            await message.answer_photo(
                photo=result_photo,
                caption=(
                    f"✅ Обработка завершена\n"
                    f"📐 Размер: {width}x{height}px\n"
                    f"🎯 Обработано: {mask_percent:.1f}% изображения"
                )
            )
            
            await status_msg.delete()
            
    except ValueError as e:
        logger.warning(f"Не найдено выделений: {e}")
        await status_msg.edit_text(
            f"❌ {str(e)}\n\n"
            "💡 Используй /help для инструкции"
        )
    except Exception as e:
        logger.error(f"Ошибка при обработке фото: {e}", exc_info=True)
        await status_msg.edit_text(f"❌ Ошибка: {str(e)}")


@dp.message(F.document)
async def handle_document(message: Message):
    """Обработчик документов"""
    document = message.document
    
    if not document.mime_type or not document.mime_type.startswith('image/'):
        await message.answer("❌ Отправь изображение (JPG, PNG или WebP)")
        return
    
    status_msg = await message.answer(
        "⏳ Анализирую изображение и ищу выделенные области..."
    )
    
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            ext = Path(document.file_name).suffix if document.file_name else '.jpg'
            input_path = Path(tmpdir) / f"input{ext}"
            output_path = Path(tmpdir) / f"output{ext}"
            
            await bot.download(document, destination=input_path)
            logger.info(f"Скачан документ от пользователя {message.from_user.id}")
            
            await status_msg.edit_text("🔍 Детектирую выделенные области...")
            
            width, height, mask_pixels = remove_watermark(
                input_path,
                output_path,
                DILATE_ITERATIONS
            )
            
            mask_percent = (mask_pixels / (width * height)) * 100
            logger.info(
                f"Обработано {width}x{height}, "
                f"маска: {mask_pixels} пикселей ({mask_percent:.1f}%)"
            )
            
            await status_msg.edit_text("🎨 Применяю inpainting...")
            
            result_doc = FSInputFile(
                output_path, 
                filename=f"cleaned_{document.file_name}"
            )
            await message.answer_document(
                document=result_doc,
                caption=(
                    f"✅ Обработка завершена\n"
                    f"📐 Размер: {width}x{height}px\n"
                    f"🎯 Обработано: {mask_percent:.1f}% изображения"
                )
            )
            
            await status_msg.delete()
            
    except ValueError as e:
        logger.warning(f"Не найдено выделений: {e}")
        await status_msg.edit_text(
            f"❌ {str(e)}\n\n"
            "💡 Используй /help для инструкции"
        )
    except Exception as e:
        logger.error(f"Ошибка при обработке документа: {e}", exc_info=True)
        await status_msg.edit_text(f"❌ Ошибка: {str(e)}")


async def main():
    """Запуск бота"""
    logger.info("🤖 Бот запущен (Smart Watermark Remover)...")
    logger.info("🎨 Режим: автоматическая детекция выделенных областей")
    
    await bot.delete_webhook(drop_pending_updates=True)
    await dp.start_polling(bot, skip_updates=True)


if __name__ == "__main__":
    asyncio.run(main())
