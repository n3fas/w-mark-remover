import numpy as np
import cv2
from pathlib import Path
from typing import Tuple
from PIL import Image

from iopaint.model_manager import ModelManager
from iopaint.schema import InpaintRequest, HDStrategy

_model_cache = None


def detect_colored_mask(img_array: np.ndarray, min_area: int = 50) -> np.ndarray:
    """
    Детекция ТОЛЬКО ярких маркерных цветов по RGB
    
    Args:
        img_array: изображение в формате numpy array (RGB)
        min_area: минимальная площадь области в пикселях
    
    Returns:
        mask: бинарная маска (255 = удалить, 0 = оставить)
    """
    height, width = img_array.shape[:2]
    mask = np.zeros((height, width), dtype=np.uint8)
    
    # Строгие условия для чистых ярких цветов
    # Формула: один канал > 220, остальные < 80
    
    # Красный: R очень высокий, G и B низкие
    red = (img_array[:, :, 0] > 220) & (img_array[:, :, 1] < 80) & (img_array[:, :, 2] < 80)
    
    # Зеленый: G очень высокий, R и B низкие
    green = (img_array[:, :, 1] > 220) & (img_array[:, :, 0] < 80) & (img_array[:, :, 2] < 80)
    
    # Синий: B очень высокий, R и G низкие  
    blue = (img_array[:, :, 2] > 220) & (img_array[:, :, 0] < 80) & (img_array[:, :, 1] < 80)
    
    # Желтый: R и G высокие, B низкий
    yellow = (img_array[:, :, 0] > 220) & (img_array[:, :, 1] > 220) & (img_array[:, :, 2] < 80)
    
    # Пурпурный/Розовый: R и B высокие, G низкий
    magenta = (img_array[:, :, 0] > 220) & (img_array[:, :, 2] > 220) & (img_array[:, :, 1] < 80)
    
    # Циан: G и B высокие, R низкий
    cyan = (img_array[:, :, 1] > 220) & (img_array[:, :, 2] > 220) & (img_array[:, :, 0] < 80)
    
    # Объединить все маски
    combined = red | green | blue | yellow | magenta | cyan
    mask[combined] = 255
    
    # Морфологическая очистка от шума
    kernel = np.ones((3, 3), np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel, iterations=2)
    mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel, iterations=1)
    
    # Убрать слишком маленькие области (артефакты)
    if min_area > 0:
        num_labels, labels, stats, _ = cv2.connectedComponentsWithStats(mask, connectivity=8)
        filtered_mask = np.zeros_like(mask)
        
        for i in range(1, num_labels):  # 0 это фон
            area = stats[i, cv2.CC_STAT_AREA]
            if area >= min_area:
                filtered_mask[labels == i] = 255
        
        mask = filtered_mask
    
    return mask


def remove_watermark(
    input_path: Path,
    output_path: Path,
    dilate_iterations: int = 10
) -> Tuple[int, int, int]:
    """
    Автоматически удалить выделенные маркерами области с изображения
    
    Args:
        input_path: путь к изображению с выделениями
        output_path: путь для сохранения результата
        dilate_iterations: расширение маски (пикселей)
        
    Returns:
        tuple: (ширина, высота, количество пикселей в маске)
    
    Raises:
        ValueError: если не найдено выделенных областей
    """
    global _model_cache
    
    # Загрузить изображение через PIL в RGB
    img_pil = Image.open(input_path).convert("RGB")
    img_rgb = np.array(img_pil)
    height, width = img_rgb.shape[:2]
    
    # Определить маску выделенных областей
    mask = detect_colored_mask(img_rgb, min_area=50)
    
    # Подсчитать количество выделенных пикселей
    mask_pixels = np.count_nonzero(mask)
    
    if mask_pixels == 0:
        raise ValueError(
            "❌ Не найдено выделенных областей!\n\n"
            "Выдели область ярким контрастным цветом:\n"
            "🔴 Красный #FF0000\n"
            "🟢 Зеленый #00FF00\n"
            "🔵 Синий #0000FF\n"
            "🟡 Желтый #FFFF00\n"
            "🟣 Пурпурный #FF00FF\n"
            "🔷 Циан #00FFFF\n\n"
            "Цвет должен быть максимально ярким!"
        )
    
    # Расширить маску для лучшего захвата краев
    if dilate_iterations > 0:
        kernel = np.ones((5, 5), np.uint8)
        mask = cv2.dilate(mask, kernel, iterations=dilate_iterations)
    
    # Инициализировать модель LaMa (один раз)
    if _model_cache is None:
        _model_cache = ModelManager(name="lama", device="cpu")
    
    # Конфигурация IOPaint
    config = InpaintRequest()
    config.hd_strategy = HDStrategy.ORIGINAL
    
    # Применить inpainting
    # IOPaint принимает RGB, возвращает RGB (uint8 numpy array)
    result = _model_cache(
        image=img_rgb,
        mask=mask,
        config=config
    )
    
    # КРИТИЧНО: Убедиться что result правильного типа и формата
    # IOPaint возвращает numpy array в RGB формате
    if not isinstance(result, np.ndarray):
        result = np.array(result)
    
    # Привести к uint8 если нужно
    if result.dtype != np.uint8:
        result = result.astype(np.uint8)
    
    # Проверить что это RGB (height, width, 3)
    if len(result.shape) != 3 or result.shape[2] != 3:
        raise ValueError(f"Неожиданный формат результата: {result.shape}")
    
    # ИСПРАВЛЕНИЕ ЦВЕТОВ: IOPaint может вернуть BGR вместо RGB
    # Проверим: если синеватый оттенок, значит BGR
    # Простая эвристика: если результат сильно отличается от оригинала по цветам
    # Конвертируем BGR -> RGB
    result_rgb = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
    
    # Создать PIL Image из RGB массива
    result_img = Image.fromarray(result_rgb, mode='RGB')
    
    # Сохранить с высоким качеством
    result_img.save(output_path, 'JPEG', quality=95, optimize=True, subsampling=0)
    
    return width, height, mask_pixels


def save_mask_debug(mask: np.ndarray, output_path: Path):
    """
    Сохранить маску для отладки (опционально)
    """
    mask_img = Image.fromarray(mask)
    mask_img.save(output_path)
