import os
import asyncio
from pathlib import Path
from typing import Optional, Dict, Any, Tuple
from loguru import logger

from PIL import Image
import numpy as np

from app.config.settings import settings
from app.models.schemas import EditOperation, TaskType
from app.utils.helpers import save_image, load_image, resize_image


class ImageEditorService:
    def __init__(self):
        self.device = settings.DEVICE
        self._diffusion_pipeline = None
        self._inpaint_pipeline = None
        self._gan_upscaler = None
        self._initialized = False
    
    async def _initialize_pipelines(self):
        if self._initialized:
            return
        
        logger.info("Initializing image editing pipelines...")
        
        try:
            await self._init_diffusion_pipeline()
            await self._init_gan_upscaler()
            self._initialized = True
            logger.info("Image editing pipelines initialized successfully")
        except Exception as e:
            logger.warning(f"Failed to initialize some pipelines: {e}")
            logger.warning("Will use fallback methods where available")
    
    async def _init_diffusion_pipeline(self):
        try:
            from diffusers import (
                StableDiffusionXLImg2ImgPipeline,
                StableDiffusionXLInpaintPipeline,
            )
            import torch
            
            model_id = settings.DIFFUSION_MODEL
            
            logger.info(f"Loading diffusion model: {model_id}")
            
            self._diffusion_pipeline = StableDiffusionXLImg2ImgPipeline.from_pretrained(
                model_id,
                torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                use_safetensors=True,
                variant="fp16" if self.device == "cuda" else None,
            )
            
            if self.device == "cuda":
                self._diffusion_pipeline.to("cuda")
            
            try:
                self._inpaint_pipeline = StableDiffusionXLInpaintPipeline.from_pretrained(
                    model_id,
                    torch_dtype=torch.float16 if self.device == "cuda" else torch.float32,
                    use_safetensors=True,
                    variant="fp16" if self.device == "cuda" else None,
                )
                if self.device == "cuda":
                    self._inpaint_pipeline.to("cuda")
            except Exception as e:
                logger.warning(f"Failed to load inpaint pipeline: {e}")
                self._inpaint_pipeline = None
            
        except ImportError as e:
            logger.warning(f"diffusers or torch not installed: {e}")
            raise
        except Exception as e:
            logger.error(f"Failed to initialize diffusion pipeline: {e}")
            raise
    
    async def _init_gan_upscaler(self):
        try:
            from app.services.gan_upscaler import GANUpscaler
            self._gan_upscaler = GANUpscaler(device=self.device)
            await self._gan_upscaler.load_model()
            logger.info("GAN upscaler initialized")
        except Exception as e:
            logger.warning(f"Failed to initialize GAN upscaler: {e}")
            self._gan_upscaler = None
    
    async def execute_edit_operation(
        self,
        operation: EditOperation,
        image_path: Optional[str] = None,
        mask_path: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        logger.info(f"Executing edit operation: {operation.type.value}")
        
        if not self._initialized:
            await self._initialize_pipelines()
        
        if operation.type in [
            TaskType.GLOBAL_ADJUSTMENT,
            TaskType.STYLE_TRANSFER,
        ]:
            return await self._execute_global_edit(operation, image_path, **kwargs)
        
        elif operation.type in [
            TaskType.LOCAL_EDIT,
            TaskType.INPAINTING,
        ]:
            return await self._execute_local_edit(operation, image_path, mask_path, **kwargs)
        
        elif operation.type == TaskType.OUTPAINTING:
            return await self._execute_outpainting(operation, image_path, **kwargs)
        
        elif operation.type == TaskType.UPSCALING:
            return await self._execute_upscaling(operation, image_path, **kwargs)
        
        elif operation.type == TaskType.DENOISING:
            return await self._execute_denoising(operation, image_path, **kwargs)
        
        else:
            logger.warning(f"Unknown operation type: {operation.type}")
            return await self._fallback_edit(operation, image_path, **kwargs)
    
    async def _execute_global_edit(
        self,
        operation: EditOperation,
        image_path: Optional[str],
        **kwargs
    ) -> Dict[str, Any]:
        if image_path and self._diffusion_pipeline:
            try:
                return await self._diffusion_img2img(operation, image_path, **kwargs)
            except Exception as e:
                logger.warning(f"Diffusion img2img failed: {e}, falling back to basic editing")
        
        return await self._fallback_basic_adjustment(operation, image_path)
    
    async def _execute_local_edit(
        self,
        operation: EditOperation,
        image_path: Optional[str],
        mask_path: Optional[str],
        **kwargs
    ) -> Dict[str, Any]:
        logger.info(f"Executing local edit: image_path={image_path}, mask_path={mask_path}")
        logger.info(f"Operation parameters: {operation.parameters}")
        logger.info(f"Additional kwargs passed: {list(kwargs.keys())}")
        
        if not image_path:
            logger.error("No image path provided for local edit")
            return {"output_path": None, "error": "No image provided"}
        
        if not mask_path:
            logger.warning("No mask path provided for local edit - this is required for inpainting")
            logger.warning("Please ensure mask is drawn/uploaded before submitting local edit tasks")
            return {
                "output_path": image_path,
                "warning": "Local edit requires mask image. Please draw or upload a mask first.",
                "needs_mask": True
            }
        
        logger.info(f"Mask image found at: {mask_path}")
        
        if not self._inpaint_pipeline:
            logger.warning("Inpaint pipeline not loaded. Please ensure diffusion model is properly initialized.")
            return {
                "output_path": image_path,
                "warning": "Inpaint model not loaded. Using original image.",
                "model_not_loaded": True
            }
        
        try:
            result = await self._diffusion_inpaint(operation, image_path, mask_path, **kwargs)
            logger.info(f"Local edit completed successfully: {result.get('output_path')}")
            return result
        except Exception as e:
            logger.error(f"Diffusion inpaint failed: {str(e)}")
            import traceback
            logger.error(f"Stack trace:\n{traceback.format_exc()}")
            return {
                "output_path": image_path,
                "warning": f"Inpainting failed: {str(e)}. Using original image.",
                "error_detail": str(e)
            }
    
    async def _execute_outpainting(
        self,
        operation: EditOperation,
        image_path: Optional[str],
        **kwargs
    ) -> Dict[str, Any]:
        logger.info("Outpainting operation - requires specialized model")
        if image_path:
            return {
                "output_path": image_path,
                "warning": "Outpainting requires specialized model, returning original image"
            }
        return {"output_path": None}
    
    async def _execute_upscaling(
        self,
        operation: EditOperation,
        image_path: Optional[str],
        **kwargs
    ) -> Dict[str, Any]:
        if image_path and self._gan_upscaler:
            try:
                scale = operation.parameters.get("scale", 2)
                output_image = await self._gan_upscaler.upscale(image_path, scale=scale)
                
                output_dir = settings.OUTPUT_DIR
                filename, output_path = save_image(output_image, output_dir, format="PNG")
                
                return {
                    "output_path": str(output_path),
                    "scale": scale,
                    "method": "GAN_RealESRGAN"
                }
            except Exception as e:
                logger.warning(f"GAN upscaling failed: {e}, falling back to basic upscaling")
        
        if image_path:
            return await self._fallback_upscaling(operation, image_path)
        
        return {"output_path": None}
    
    async def _execute_denoising(
        self,
        operation: EditOperation,
        image_path: Optional[str],
        **kwargs
    ) -> Dict[str, Any]:
        if image_path:
            try:
                import cv2
                
                image = load_image(image_path)
                img_array = np.array(image)
                
                strength = operation.parameters.get("strength", 0.5)
                h = int(strength * 20)
                
                if len(img_array.shape) == 3:
                    denoised = cv2.fastNlMeansDenoisingColored(img_array, None, h, h, 7, 21)
                else:
                    denoised = cv2.fastNlMeansDenoising(img_array, None, h, 7, 21)
                
                output_image = Image.fromarray(denoised)
                
                output_dir = settings.OUTPUT_DIR
                filename, output_path = save_image(output_image, output_dir, format="PNG")
                
                return {
                    "output_path": str(output_path),
                    "method": "OpenCV_NLMeans"
                }
            except Exception as e:
                logger.warning(f"Denoising failed: {e}")
                return {"output_path": image_path, "warning": "Denoising failed, returning original"}
        
        return {"output_path": None}
    
    async def _diffusion_img2img(
        self,
        operation: EditOperation,
        image_path: str,
        **kwargs
    ) -> Dict[str, Any]:
        import torch
        
        image = load_image(image_path)
        image = resize_image(image, max_size=1024)
        
        prompt = operation.parameters.get("prompt", operation.description)
        negative_prompt = operation.parameters.get(
            "negative_prompt",
            "blurry, low quality, distorted, ugly, watermark"
        )
        strength = kwargs.get("strength", operation.parameters.get("strength", 0.75))
        guidance_scale = kwargs.get("guidance_scale", 7.5)
        num_inference_steps = kwargs.get("num_inference_steps", 30)
        seed = kwargs.get("seed", operation.parameters.get("seed"))
        
        generator = None
        if seed is not None:
            generator = torch.Generator(device=self.device).manual_seed(seed)
        
        logger.info(f"Running img2img with prompt: {prompt}")
        
        result = self._diffusion_pipeline(
            prompt=prompt,
            negative_prompt=negative_prompt,
            image=image,
            strength=strength,
            guidance_scale=guidance_scale,
            num_inference_steps=num_inference_steps,
            generator=generator,
        )
        
        output_image = result.images[0]
        
        output_dir = settings.OUTPUT_DIR
        filename, output_path = save_image(output_image, output_dir, format="PNG")
        
        return {
            "output_path": str(output_path),
            "prompt": prompt,
            "negative_prompt": negative_prompt,
            "strength": strength,
            "method": "StableDiffusionXL_Img2Img"
        }
    
    async def _diffusion_inpaint(
        self,
        operation: EditOperation,
        image_path: str,
        mask_path: str,
        **kwargs
    ) -> Dict[str, Any]:
        import torch
        
        image = load_image(image_path)
        mask = load_image(mask_path)
        
        image = resize_image(image, max_size=1024)
        mask = mask.resize(image.size, Image.Resampling.LANCZOS)
        
        prompt = operation.parameters.get("prompt", operation.description)
        negative_prompt = operation.parameters.get(
            "negative_prompt",
            "blurry, low quality, distorted"
        )
        strength = kwargs.get("strength", operation.parameters.get("strength", 0.8))
        guidance_scale = kwargs.get("guidance_scale", 7.5)
        num_inference_steps = kwargs.get("num_inference_steps", 30)
        seed = kwargs.get("seed")
        
        generator = None
        if seed is not None:
            generator = torch.Generator(device=self.device).manual_seed(seed)
        
        logger.info(f"Running inpainting with prompt: {prompt}")
        
        result = self._inpaint_pipeline(
            prompt=prompt,
            negative_prompt=negative_prompt,
            image=image,
            mask_image=mask,
            strength=strength,
            guidance_scale=guidance_scale,
            num_inference_steps=num_inference_steps,
            generator=generator,
        )
        
        output_image = result.images[0]
        
        output_dir = settings.OUTPUT_DIR
        filename, output_path = save_image(output_image, output_dir, format="PNG")
        
        return {
            "output_path": str(output_path),
            "prompt": prompt,
            "method": "StableDiffusionXL_Inpaint"
        }
    
    async def _fallback_edit(
        self,
        operation: EditOperation,
        image_path: Optional[str],
        **kwargs
    ) -> Dict[str, Any]:
        logger.warning(f"Using fallback edit for operation: {operation.type}")
        if image_path:
            return {
                "output_path": image_path,
                "warning": f"Operation {operation.type} not fully implemented, returning original image"
            }
        return {"output_path": None}
    
    async def _fallback_basic_adjustment(
        self,
        operation: EditOperation,
        image_path: Optional[str]
    ) -> Dict[str, Any]:
        if not image_path:
            return {"output_path": None}
        
        try:
            from PIL import ImageEnhance, ImageFilter
            
            image = load_image(image_path)
            adjusted = image
            
            adjustment = operation.parameters.get("adjustment")
            value = operation.parameters.get("value", 1.0)
            
            if adjustment == "brightness":
                enhancer = ImageEnhance.Brightness(adjusted)
                adjusted = enhancer.enhance(value)
            elif adjustment == "contrast":
                enhancer = ImageEnhance.Contrast(adjusted)
                adjusted = enhancer.enhance(value)
            elif adjustment == "color":
                enhancer = ImageEnhance.Color(adjusted)
                adjusted = enhancer.enhance(value)
            elif adjustment == "sharpness":
                enhancer = ImageEnhance.Sharpness(adjusted)
                adjusted = enhancer.enhance(value)
            elif operation.parameters.get("blur"):
                adjusted = adjusted.filter(ImageFilter.GaussianBlur(radius=operation.parameters["blur"]))
            
            output_dir = settings.OUTPUT_DIR
            filename, output_path = save_image(adjusted, output_dir, format="PNG")
            
            return {
                "output_path": str(output_path),
                "method": "PIL_Basic_Adjustment",
                "adjustment": adjustment,
                "value": value
            }
        except Exception as e:
            logger.error(f"Basic adjustment failed: {e}")
            return {"output_path": image_path, "warning": "Adjustment failed"}
    
    async def _fallback_upscaling(
        self,
        operation: EditOperation,
        image_path: str
    ) -> Dict[str, Any]:
        try:
            image = load_image(image_path)
            scale = operation.parameters.get("scale", 2)
            
            new_width = image.width * scale
            new_height = image.height * scale
            
            upscaled = image.resize((new_width, new_height), Image.Resampling.LANCZOS)
            
            output_dir = settings.OUTPUT_DIR
            filename, output_path = save_image(upscaled, output_dir, format="PNG")
            
            return {
                "output_path": str(output_path),
                "scale": scale,
                "method": "PIL_Lanczos"
            }
        except Exception as e:
            logger.error(f"Basic upscaling failed: {e}")
            return {"output_path": image_path}
