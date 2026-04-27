import sys
from pathlib import Path
from contextlib import asynccontextmanager
from typing import Optional, Dict, Any

from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from loguru import logger
from pydantic import ValidationError

from app.config.settings import settings
from app.api.routes import router as api_router
from app.utils.errors import (
    AppException,
    ErrorCode,
    create_error_response,
    map_exception_to_app_exception,
    log_exception,
)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.remove()
    logger.add(
        sys.stdout,
        colorize=True,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="INFO"
    )
    
    log_dir = Path(settings.LOG_DIR)
    log_dir.mkdir(parents=True, exist_ok=True)
    
    logger.add(
        log_dir / "app_{time:YYYY-MM-DD}.log",
        rotation="00:00",
        retention="7 days",
        level="DEBUG",
        encoding="utf-8"
    )
    
    logger.info(f"Starting {settings.APP_NAME} v{settings.APP_VERSION}")
    logger.info(f"Device: {settings.DEVICE}")
    logger.info(f"LLM Provider: {settings.LLM_PROVIDER}")
    logger.info(f"Diffusion Model: {settings.DIFFUSION_MODEL}")
    
    yield
    
    logger.info("Application shutting down...")


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="An interactive image editing system combining deep learning and language models",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(AppException)
async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    logger.warning(
        f"AppException: {exc.error_code} - {exc.message} "
        f"(Path: {request.url.path}, Method: {request.method})"
    )
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "success": False,
            "error": {
                "code": exc.error_code,
                "message": exc.message,
                "suggestion": exc.suggestion,
                "details": exc.details,
            },
        },
    )


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(
    request: Request, 
    exc: RequestValidationError
) -> JSONResponse:
    error_details = []
    
    for error in exc.errors():
        loc = error.get("loc", [])
        field = ".".join(str(l) for l in loc) if loc else "unknown"
        msg = error.get("msg", "Invalid value")
        typ = error.get("type", "unknown")
        
        error_details.append({
            "field": field,
            "message": msg,
            "type": typ,
        })
        
        logger.warning(
            f"Validation error at {field}: {msg} "
            f"(Path: {request.url.path}, Type: {typ})"
        )
    
    fields = [e["field"] for e in error_details]
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "error": {
                "code": ErrorCode.INVALID_PARAMETER.value,
                "message": f"参数验证失败，共 {len(error_details)} 个错误",
                "suggestion": "请检查以下字段的输入值是否符合要求",
                "details": {
                    "field_count": len(error_details),
                    "fields": fields,
                    "errors": error_details,
                },
            },
        },
    )


@app.exception_handler(ValidationError)
async def pydantic_validation_handler(
    request: Request,
    exc: ValidationError
) -> JSONResponse:
    error_details = []
    
    for error in exc.errors():
        loc = error.get("loc", [])
        field = ".".join(str(l) for l in loc) if loc else "unknown"
        msg = error.get("msg", "Invalid value")
        
        error_details.append({
            "field": field,
            "message": msg,
        })
    
    logger.warning(
        f"Pydantic validation error: {exc} "
        f"(Path: {request.url.path})"
    )
    
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={
            "success": False,
            "error": {
                "code": ErrorCode.INVALID_PARAMETER.value,
                "message": "数据验证失败",
                "suggestion": "请检查输入数据是否符合要求",
                "details": {
                    "errors": error_details,
                },
            },
        },
    )


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    app_exc = map_exception_to_app_exception(
        exc, 
        context=f"Path: {request.url.path}, Method: {request.method}"
    )
    
    return JSONResponse(
        status_code=app_exc.status_code,
        content={
            "success": False,
            "error": {
                "code": app_exc.error_code,
                "message": app_exc.message,
                "suggestion": app_exc.suggestion,
                "details": app_exc.details,
            },
        },
    )


app.include_router(api_router)


@app.get("/")
async def root() -> Dict[str, Any]:
    return {
        "success": True,
        "data": {
            "name": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "status": "running",
            "api_docs": "/docs",
            "api_prefix": settings.API_PREFIX,
        },
    }


@app.get("/health")
async def health_check() ->