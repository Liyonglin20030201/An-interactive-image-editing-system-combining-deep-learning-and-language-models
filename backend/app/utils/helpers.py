import os
import uuid
import base64
import io
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple
from loguru import logger

from PIL import Image
import numpy as np


def generate_unique_id() -> str:
    return str(uuid.uuid4())


def ensure_directory(directory_path: str) -> Path:
    path = Path(directory_path)
    path.mkdir(parents=True, exist_ok=True)
    return path


def save_image(
    image: Image.Image,
    output_dir: str,
    filename: Optional[str] = None,
    format: str = "PNG"
) -> Tuple[str, Path]:
    if filename is None:
        filename = f"{generate_unique_id()}.{format.lower()}"
    
    output_path = ensure_directory(output_dir) / filename
    
    if format == "JPEG" and image.mode == "RGBA":
        image = image.convert("RGB")
    
    image.save(output_path, format=format, quality=95 if format == "JPEG" else None)
    logger.info(f"Image saved to: {output_path}")
    
    return filename, output_path


def load_image(image_path: str) -> Image.Image:
    try:
        image = Image.open(image_path)
        if image.mode == "RGBA":
            image = image.convert("RGB")
        return image
    except Exception as e:
        logger.error(f"Failed to load image from {image_path}: {e}")
        raise


def image_to_base64(image: Image.Image, format: str = "PNG") -> str:
    buffer = io.BytesIO()
    if format == "JPEG" and image.mode == "RGBA":
        image = image.convert("RGB")
    image.save(buffer, format=format)
    buffer.seek(0)
    return base64.b64encode(buffer.getvalue()).decode("utf-8")


def base64_to_image(base64_string: str) -> Image.Image:
    try:
        if "," in base64_string:
            base64_string = base64_string.split(",")[1]
        image_data = base64.b64decode(base64_string)
        buffer = io.BytesIO(image_data)
        return Image.open(buffer).convert("RGB")
    except Exception as e:
        logger.error(f"Failed to decode base64 image: {e}")
        raise


def resize_image(image: Image.Image, max_size: int = 1024) -> Image.Image:
    width, height = image.size
    if width <= max_size and height <= max_size:
        return image
    
    if width > height:
        new_width = max_size
        new_height = int(height * (max_size / width))
    else:
        new_height = max_size
        new_width = int(width * (max_size / height))
    
    return image.resize((new_width, new_height), Image.Resampling.LANCZOS)


def create_timestamped_filename(prefix: str = "", extension: str = "png") -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    unique_id = generate_unique_id()[:8]
    if prefix:
        return f"{prefix}_{timestamp}_{unique_id}.{extension}"
    return f"{timestamp}_{unique_id}.{extension}"


def get_file_info(file_path: str) -> dict:
    path = Path(file_path)
    stat = path.stat()
    
    try:
        with Image.open(file_path) as img:
            width, height = img.size
            mode = img.mode
    except:
        width, height, mode = None, None, None
    
    return {
        "name": path.name,
        "path": str(path.absolute()),
        "size": stat.st_size,
        "width": width,
        "height": height,
        "mode": mode,
        "created": datetime.fromtimestamp(stat.st_ctime),
        "modified": datetime.fromtimestamp(stat.st_mtime),
    }


def cleanup_old_files(directory: str, max_age_hours: int = 24) -> int:
    import time
    
    directory_path = Path(directory)
    if not directory_path.exists():
        return 0
    
    cleaned_count = 0
    current_time = time.time()
    max_age_seconds = max_age_hours * 3600
    
    for file_path in directory_path.iterdir():
        if file_path.is_file():
            file_age = current_time - file_path.stat().st_mtime
            if file_age > max_age_seconds:
                try:
                    file_path.unlink()
                    cleaned_count += 1
                    logger.info(f"Cleaned old file: {file_path}")
                except Exception as e:
                    logger.warning(f"Failed to clean file {file_path}: {e}")
    
    if cleaned_count > 0:
        logger.info(f"Cleaned {cleaned_count} old files from {directory}")
    
    return cleaned_count
