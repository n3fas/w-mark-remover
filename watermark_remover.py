import numpy as np
from pathlib import Path
from typing import Tuple
from PIL import Image
import cv2

from iopaint.model_manager import ModelManager
from iopaint.schema import InpaintRequest, HDStrategy

_model_cache = None


def remove_watermark(
    input_path: Path,
    output_path: Path, 
    watermark_width: int = 230,
    watermark_height: int = 110,
    offset_right: int = 5,
    offset_bottom: int = 5
) -> Tuple[int, int]:
    """Удалить водяной знак с помощью IOPaint (LaMa)"""
    global _model_cache
    
    # Загрузить изображение через PIL (RGB)
    img = Image.open(input_path).convert("RGB")
    img_array = np.array(img)
    height, width = img_array.shape[:2]
    
    x = width - watermark_width - offset_right
    y = height - watermark_height - offset_bottom
    
    if x < 0 or y < 0:
        raise ValueError(
            f"Водяной знак {watermark_width}x{watermark_height} "
            f"слишком большой для изображения {width}x{height}"
        )
    
    mask = np.zeros((height, width), dtype=np.uint8)
    mask[y:y+watermark_height, x:x+watermark_width] = 255
    
    if _model_cache is None:
        _model_cache = ModelManager(name="lama", device="cpu")
    
    config = InpaintRequest()
    config.hd_strategy = HDStrategy.ORIGINAL
    
    # IOPaint работает с RGB, результат тоже RGB
    result = _model_cache(
        image=img_array,
        mask=mask,
        config=config
    )
    
    if result.shape[2] == 3:
        # Проверить, нужна ли конверсия BGR -> RGB
        result_rgb = cv2.cvtColor(result, cv2.COLOR_BGR2RGB)
        result_img = Image.fromarray(result_rgb, mode='RGB')
    else:
        result_img = Image.fromarray(result, mode='RGB')

    result_img.save(output_path, 'JPEG', quality=95, optimize=True)
    
    return width, height
