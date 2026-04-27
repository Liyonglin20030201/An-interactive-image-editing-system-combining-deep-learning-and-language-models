from enum import Enum
from typing import Optional, Any, Dict
from fastapi import HTTPException, status
from loguru import logger


class ErrorCode(str, Enum):
    SUCCESS = "SUCCESS"
    
    INVALID_PARAMETER = "INVALID_PARAMETER"
    MISSING_REQUIRED_FIELD = "MISSING_REQUIRED_FIELD"
    INVALID_IMAGE_FORMAT = "INVALID_IMAGE_FORMAT"
    IMAGE_TOO_LARGE = "IMAGE_TOO_LARGE"
    INVALID_IMAGE_FILE = "INVALID_IMAGE_FILE"
    
    IMAGE_NOT_FOUND = "IMAGE_NOT_FOUND"
    TASK_NOT_FOUND = "TASK_NOT_FOUND"
    MASK_NOT_FOUND = "MASK_NOT_FOUND"
    
    TASK_ALREADY_COMPLETED = "TASK_ALREADY_COMPLETED"
    TASK_CANNOT_BE_CANCELLED = "TASK_CANNOT_BE_CANCELLED"
    TASK_FAILED = "TASK_FAILED"
    TASK_NOT_COMPLETED = "TASK_NOT_COMPLETED"
    
    LLM_SERVICE_ERROR = "LLM_SERVICE_ERROR"
    LLM_API_KEY_MISSING = "LLM_API_KEY_MISSING"
    LLM_API_ERROR = "LLM_API_ERROR"
    LLM_RESPONSE_PARSE_ERROR = "LLM_RESPONSE_PARSE_ERROR"
    
    MODEL_NOT_LOADED = "MODEL_NOT_LOADED"
    MODEL_LOAD_ERROR = "MODEL_LOAD_ERROR"
    MODEL_INFERENCE_ERROR = "MODEL_INFERENCE_ERROR"
    CUDA_OUT_OF_MEMORY = "CUDA_OUT_OF_MEMORY"
    
    FILE_OPERATION_ERROR = "FILE_OPERATION_ERROR"
    PERMISSION_DENIED = "PERMISSION_DENIED"
    STORAGE_FULL = "STORAGE_FULL"
    
    INTERNAL_ERROR = "INTERNAL_ERROR"
    SERVICE_UNAVAILABLE = "SERVICE_UNAVAILABLE"
    TIMEOUT = "TIMEOUT"


ERROR_MESSAGES = {
    ErrorCode.INVALID_PARAMETER: "参数无效",
    ErrorCode.MISSING_REQUIRED_FIELD: "缺少必填字段",
    ErrorCode.INVALID_IMAGE_FORMAT: "不支持的图片格式",
    ErrorCode.IMAGE_TOO_LARGE: "图片文件过大",
    ErrorCode.INVALID_IMAGE_FILE: "图片文件损坏或无效",
    
    ErrorCode.IMAGE_NOT_FOUND: "图片不存在",
    ErrorCode.TASK_NOT_FOUND: "任务不存在",
    ErrorCode.MASK_NOT_FOUND: "遮罩图片不存在",
    
    ErrorCode.TASK_ALREADY_COMPLETED: "任务已完成",
    ErrorCode.TASK_CANNOT_BE_CANCELLED: "任务无法取消",
    ErrorCode.TASK_FAILED: "任务执行失败",
    ErrorCode.TASK_NOT_COMPLETED: "任务尚未完成",
    
    ErrorCode.LLM_SERVICE_ERROR: "大语言模型服务错误",
    ErrorCode.LLM_API_KEY_MISSING: "未配置 OpenAI API Key",
    ErrorCode.LLM_API_ERROR: "OpenAI API 调用失败",
    ErrorCode.LLM_RESPONSE_PARSE_ERROR: "LLM 响应解析失败",
    
    ErrorCode.MODEL_NOT_LOADED: "模型未加载",
    ErrorCode.MODEL_LOAD_ERROR: "模型加载失败",
    ErrorCode.MODEL_INFERENCE_ERROR: "模型推理失败",
    ErrorCode.CUDA_OUT_OF_MEMORY: "GPU 显存不足",
    
    ErrorCode.FILE_OPERATION_ERROR: "文件操作失败",
    ErrorCode.PERMISSION_DENIED: "权限不足",
    ErrorCode.STORAGE_FULL: "存储空间不足",
    
    ErrorCode.INTERNAL_ERROR: "内部服务器错误",
    ErrorCode.SERVICE_UNAVAILABLE: "服务暂不可用",
    ErrorCode.TIMEOUT: "请求超时",
}


ERROR_SUGGESTIONS = {
    ErrorCode.INVALID_PARAMETER: "请检查输入参数是否符合要求",
    ErrorCode.MISSING_REQUIRED_FIELD: "请确保填写所有必填字段",
    ErrorCode.INVALID_IMAGE_FORMAT: "支持的格式：JPG、PNG、WebP、BMP",
    ErrorCode.IMAGE_TOO_LARGE: "请压缩图片后重新上传",
    ErrorCode.INVALID_IMAGE_FILE: "请确保图片文件未损坏",
    
    ErrorCode.IMAGE_NOT_FOUND: "请检查图片 ID 是否正确",
    ErrorCode.TASK_NOT_FOUND: "请检查任务 ID 是否正确",
    ErrorCode.MASK_NOT_FOUND: "请确保已上传遮罩图片",
    
    ErrorCode.TASK_CANNOT_BE_CANCELLED: "只有待处理和处理中的任务可以取消",
    ErrorCode.TASK_NOT_COMPLETED: "请等待任务完成后再获取结果",
    
    ErrorCode.LLM_API_KEY_MISSING: "请在 .env 文件中配置 OPENAI_API_KEY，或使用内置规则解析",
    ErrorCode.LLM_API_ERROR: "请检查网络连接和 API Key 是否有效",
    ErrorCode.LLM_RESPONSE_PARSE_ERROR: "系统将使用内置规则解析您的指令",
    
    ErrorCode.MODEL_LOAD_ERROR: "请检查网络连接和模型配置，首次运行需要下载模型",
    ErrorCode.MODEL_INFERENCE_ERROR: "请尝试使用较小的图片尺寸",
    ErrorCode.CUDA_OUT_OF_MEMORY: "请减小图片尺寸或切换到 CPU 模式 (DEVICE=cpu)",
    
    ErrorCode.FILE_OPERATION_ERROR: "请检查文件权限和磁盘空间",
    ErrorCode.PERMISSION_DENIED: "请检查文件权限设置",
    ErrorCode.STORAGE_FULL: "请清理磁盘空间后重试",
    
    ErrorCode.INTERNAL_ERROR: "请稍后重试，如问题持续请联系技术支持",
    ErrorCode.SERVICE_UNAVAILABLE: "服务正在初始化，请稍后重试",
    ErrorCode.TIMEOUT: "操作超时，请稍后重试",
}


HTTP_STATUS_CODES = {
    ErrorCode.INVALID_PARAMETER: status.HTTP_400_BAD_REQUEST,
    ErrorCode.MISSING_REQUIRED_FIELD: status.HTTP_400_BAD_REQUEST,
    ErrorCode.INVALID_IMAGE_FORMAT: status.HTTP_400_BAD_REQUEST,
    ErrorCode.IMAGE_TOO_LARGE: status.HTTP_400_BAD_REQUEST,
    ErrorCode.INVALID_IMAGE_FILE: status.HTTP_400_BAD_REQUEST,
    
    ErrorCode.IMAGE_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    ErrorCode.TASK_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    ErrorCode.MASK_NOT_FOUND: status.HTTP_404_NOT_FOUND,
    
    ErrorCode.TASK_ALREADY_COMPLETED: status.HTTP_400_BAD_REQUEST,
    ErrorCode.TASK_CANNOT_BE_CANCELLED: status.HTTP_400_BAD_REQUEST,
    ErrorCode.TASK_FAILED: status.HTTP_500_INTERNAL_SERVER_ERROR,
    ErrorCode.TASK_NOT_COMPLETED: status.HTTP_400_BAD_REQUEST,
    
    ErrorCode.LLM_SERVICE_ERROR: status.HTTP_500_INTERNAL_SERVER_ERROR,
    ErrorCode.LLM_API_KEY_MISSING: status.HTTP_503_SERVICE_UNAVAILABLE,
    ErrorCode.LLM_API_ERROR: status.HTTP_502_BAD_GATEWAY,
    ErrorCode.LLM_RESPONSE_PARSE_ERROR: status.HTTP_500_INTERNAL_SERVER_ERROR,
    
    ErrorCode.MODEL_NOT_LOADED: status.HTTP_503_SERVICE_UNAVAILABLE,
    ErrorCode.MODEL_LOAD_ERROR: status.HTTP_500_INTERNAL_SERVER_ERROR,
    ErrorCode.MODEL_INFERENCE_ERROR: status.HTTP_500_INTERNAL_SERVER_ERROR,
    ErrorCode.CUDA_OUT_OF_MEMORY: status.HTTP_500_INTERNAL_SERVER_ERROR,
    
    ErrorCode.FILE_OPERATION_ERROR: status.HTTP_500_INTERNAL_SERVER_ERROR,
    ErrorCode.PERMISSION_DENIED: status.HTTP_403_FORBIDDEN,
    ErrorCode.STORAGE_FULL: status.HTTP_507_INSUFFICIENT_STORAGE,
    
    ErrorCode.INTERNAL_ERROR: status.HTTP_500_INTERNAL_SERVER_ERROR,
    ErrorCode.SERVICE_UNAVAILABLE: status.HTTP_503_SERVICE_UNAVAILABLE,
    ErrorCode.TIMEOUT: status.HTTP_504_GATEWAY_TIMEOUT,
}


class AppException(HTTPException):
    def __init__(
        self,
        error_code: ErrorCode,
        message: Optional[str] = None,
        suggestion: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
    ):
        self.error_code = error_code.value
        self.message = message or ERROR_MESSAGES.get(error_code, "未知错误")
        self.suggestion = suggestion or ERROR_SUGGESTIONS.get(error_code, "")
        self.details = details or {}
        
        status_code = HTTP_STATUS_CODES.get(error_code, status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        super().__init__(
            status_code=status_code,
            detail={
                "error": {
                    "code": self.error_code,
                    "message": self.message,
                    "suggestion": self.suggestion,
                    "details": self.details,
                },
                "success": False,
            }
        )


class ValidationError(AppException):
    def __init__(
        self,
        field: str,
        message: str,
        suggestion: Optional[str] = None,
    ):
        super().__init__(
            error_code=ErrorCode.INVALID_PARAMETER,
            message=message,
            suggestion=suggestion,
            details={"field": field},
        )


class MissingFieldError(AppException):
    def __init__(
        self,
        field: str,
        suggestion: Optional[str] = None,
    ):
        super().__init__(
            error_code=ErrorCode.MISSING_REQUIRED_FIELD,
            message=f"缺少必填字段: {field}",
            suggestion=suggestion or f"请提供 '{field}' 字段的值",
            details={"field": field},
        )


class ImageNotFoundError(AppException):
    def __init__(
        self,
        image_id: str,
        suggestion: Optional[str] = None,
    ):
        super().__init__(
            error_code=ErrorCode.IMAGE_NOT_FOUND,
            message=f"图片不存在: {image_id}",
            suggestion=suggestion,
            details={"image_id": image_id},
        )


class TaskNotFoundError(AppException):
    def __init__(
        self,
        task_id: str,
        suggestion: Optional[str] = None,
    ):
        super().__init__(
            error_code=ErrorCode.TASK_NOT_FOUND,
            message=f"任务不存在: {task_id}",
            suggestion=suggestion,
            details={"task_id": task_id},
        )


def create_error_response(
    error_code: ErrorCode,
    message: Optional[str] = None,
    suggestion: Optional[str] = None,
    details: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    return {
        "success": False,
        "error": {
            "code": error_code.value,
            "message": message or ERROR_MESSAGES.get(error_code, "未知错误"),
            "suggestion": suggestion or ERROR_SUGGESTIONS.get(error_code, ""),
            "details": details or {},
        },
    }


def create_success_response(
    data: Optional[Any] = None,
    message: str = "操作成功",
) -> Dict[str, Any]:
    response = {
        "success": True,
        "message": message,
    }
    if data is not None:
        response["data"] = data
    return response


def log_exception(
    error_code: ErrorCode,
    exception: Exception,
    context: Optional[str] = None,
) -> None:
    import traceback
    
    error_msg = f"[{error_code.value}] {ERROR_MESSAGES.get(error_code, 'Unknown error')}"
    if context:
        error_msg = f"{error_msg} - Context: {context}"
    
    logger.error(error_msg)
    logger.error(f"Exception: {str(exception)}")
    logger.error(f"Stack trace:\n{traceback.format_exc()}")


def map_exception_to_app_exception(exc: Exception, context: Optional[str] = None) -> AppException:
    import torch
    
    if "CUDA out of memory" in str(exc) or "cuda" in str(exc).lower():
        log_exception(ErrorCode.CUDA_OUT_OF_MEMORY, exc, context)
        return AppException(
            error_code=ErrorCode.CUDA_OUT_OF_MEMORY,
            message="GPU 显存不足，请减小图片尺寸或切换到 CPU 模式",
        )
    
    if isinstance(exc, FileNotFoundError):
        log_exception(ErrorCode.FILE_OPERATION_ERROR, exc, context)
        return AppException(
            error_code=ErrorCode.FILE_OPERATION_ERROR,
            message=f"文件操作失败: {str(exc)}",
        )
    
    if isinstance(exc, PermissionError):
        log_exception(ErrorCode.PERMISSION_DENIED, exc, context)
        return AppException(
            error_code=ErrorCode.PERMISSION_DENIED,
            message=f"权限不足: {str(exc)}",
        )
    
    if isinstance(exc, TimeoutError):
        log_exception(ErrorCode.TIMEOUT, exc, context)
        return AppException(
            error_code=ErrorCode.TIMEOUT,
            message=f"操作超时: {str(exc)}",
        )
    
    log_exception(ErrorCode.INTERNAL_ERROR, exc, context)
    return AppException(
        error_code=ErrorCode.INTERNAL_ERROR,
        message=f"内部错误: {str(exc)}",
    )
