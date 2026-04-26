import os
import torch
from pathlib import Path
from typing import Optional, Tuple
from loguru import logger

from PIL import Image
import numpy as np

from app.config.settings import settings
from app.utils.helpers import ensure_directory


class GANUpscaler:
    def __init__(self, device: str = None):
        self.device = device or settings.DEVICE
        self.model = None
        self.model_path = None
        self.scale = 4
    
    async def load_model(self, model_name: Optional[str] = None) -> bool:
        model_name = model_name or settings.GAN_MODEL
        
        try:
            from basicsr.archs.rrdbnet_arch import RRDBNet
            from realesrgan import RealESRGANer
            
            logger.info(f"Loading RealESRGAN model: {model_name}")
            
            if model_name == "RealESRGAN_x4plus":
                model = RRDBNet(
                    num_in_ch=3,
                    num_out_ch=3,
                    num_feat=64,
                    num_block=23,
                    num_grow_ch=32,
                    scale=4
                )
                netscale = 4
                model_url = 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth'
            elif model_name == "RealESRGAN_x4plus_anime_6B":
                model = RRDBNet(
                    num_in_ch=3,
                    num_out_ch=3,
                    num_feat=64,
                    num_block=6,
                    num_grow_ch=32,
                    scale=4
                )
                netscale = 4
                model_url = 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.2.2.4/RealESRGAN_x4plus_anime_6B.pth'
            else:
                logger.warning(f"Unknown model: {model_name}, using RealESRGAN_x4plus")
                model = RRDBNet(
                    num_in_ch=3,
                    num_out_ch=3,
                    num_feat=64,
                    num_block=23,
                    num_grow_ch=32,
                    scale=4
                )
                netscale = 4
                model_url = 'https://github.com/xinntao/Real-ESRGAN/releases/download/v0.1.0/RealESRGAN_x4plus.pth'
            
            model_dir = ensure_directory("models/realesrgan")
            model_path = model_dir / f"{model_name}.pth"
            
            if not model_path.exists():
                logger.info(f"Model not found at {model_path}, will attempt to download")
                self.model_path = None
            else:
                self.model_path = str(model_path)
            
            self.model = RealESRGANer(
                scale=netscale,
                model_path=str(model_path) if model_path.exists() else None,
                model=model,
                pre_pad=10,
                half=self.device == "cuda",
                gpu_id=0 if self.device == "cuda" else None
            )
            
            self.scale = netscale
            logger.info(f"RealESRGAN model loaded successfully on {self.device}")
            return True
            
        except ImportError as e:
            logger.warning(f"RealESRGAN not installed: {e}")
            logger.warning("GAN upscaling will not be available. Install with:")
            logger.warning("pip install realesrgan basicsr")
            return False
        except Exception as e:
            logger.error(f"Failed to load GAN model: {e}")
            return False
    
    async def upscale(
        self,
        image_path: str,
        scale: int = 2,
        tile_size: int = 0,
        tile_pad: int = 10,
        pre_pad: int = 0
    ) -> Image.Image:
        if not self.model:
            raise RuntimeError("GAN model not loaded. Call load_model() first.")
        
        logger.info(f"Upscaling image: {image_path} with scale={scale}")
        
        try:
            import cv2
            
            img = cv2.imread(image_path, cv2.IMREAD_UNCHANGED)
            if img is None:
                raise ValueError(f"Could not read image from {image_path}")
            
            if len(img.shape) == 3 and img.shape[2] == 4:
                img_mode = 'RGBA'
            else:
                img_mode = None
            
            output, _ = self.model.enhance(
                img,
                outscale=scale,
                tile_size=tile_size,
                tile_pad=tile_pad,
                pre_pad=pre_pad
            )
            
            if img_mode == 'RGBA':
                output = cv2.cvtColor(output, cv2.COLOR_BGRA2RGBA)
            else:
                output = cv2.cvtColor(output, cv2.COLOR_BGR2RGB)
            
            pil_image = Image.fromarray(output)
            
            logger.info(f"Image upscaled: {pil_image.size}")
            return pil_image
            
        except Exception as e:
            logger.error(f"GAN upscaling failed: {e}")
            raise
    
    def upscale_from_pil(
        self,
        image: Image.Image,
        scale: int = 2
    ) -> Image.Image:
        import tempfile
        
        with tempfile.NamedTemporaryFile(suffix='.png', delete=False) as tmp:
            temp_path = tmp.name
            image.save(temp_path)
        
        try:
            result = self.upscale(temp_path, scale=scale)
            return result
        finally:
            if os.path.exists(temp_path):
                os.unlink(temp_path)


class SimpleGANUpscaler:
    """
    A fallback GAN implementation using basic PyTorch for demonstration.
    This is not a real super-resolution model - it's a placeholder.
    For real GAN upscaling, use the RealESRGAN-based GANUpscaler above.
    """
    
    def __init__(self, device: str = None):
        self.device = device or settings.DEVICE
        self.model = None
    
    async def load_model(self) -> bool:
        logger.warning("Using SimpleGANUpscaler - this is a placeholder, not a real GAN model")
        logger.warning("For real GAN upscaling, install RealESRGAN: pip install realesrgan")
        return True
    
    async def upscale(
        self,
        image_path: str,
        scale: int = 2
    ) -> Image.Image:
        from PIL import Image
        
        logger.info(f"Using simple upscaling (fallback) for {image_path}")
        
        image = Image.open(image_path).convert("RGB")
        new_size = (image.width * scale, image.height * scale)
        
        upscaled = image.resize(new_size, Image.Resampling.LANCZOS)
        
        return upscaled
