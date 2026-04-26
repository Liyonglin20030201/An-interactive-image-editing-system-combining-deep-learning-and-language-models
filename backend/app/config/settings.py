from pydantic_settings import BaseSettings
from typing import Optional


class Settings(BaseSettings):
    APP_NAME: str = "Interactive Image Editing System"
    APP_VERSION: str = "1.0.0"
    API_PREFIX: str = "/api/v1"
    
    LLM_PROVIDER: str = "openai"
    OPENAI_API_KEY: Optional[str] = None
    OPENAI_MODEL: str = "gpt-4-turbo-preview"
    
    HF_TOKEN: Optional[str] = None
    
    DIFFUSION_MODEL: str = "stabilityai/stable-diffusion-xl-base-1.0"
    DIFFUSION_REFINER: Optional[str] = "stabilityai/stable-diffusion-xl-refiner-1.0"
    
    GAN_MODEL: str = "RealESRGAN_x4plus"
    
    DEVICE: str = "cuda"
    
    MAX_IMAGE_SIZE: int = 1024
    UPLOAD_DIR: str = "uploads"
    OUTPUT_DIR: str = "outputs"
    LOG_DIR: str = "logs"
    
    MAX_TASKS: int = 10
    TASK_TIMEOUT: int = 300
    
    class Config:
        env_file = ".env"
        case_sensitive = True
        extra = "ignore"


settings = Settings()
