from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from enum import Enum
from datetime import datetime


class TaskType(str, Enum):
    GLOBAL_ADJUSTMENT = "global_adjustment"
    LOCAL_EDIT = "local_edit"
    STYLE_TRANSFER = "style_transfer"
    INPAINTING = "inpainting"
    OUTPAINTING = "outpainting"
    UPSCALING = "upscaling"
    DENOISING = "denoising"


class TaskStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class EditOperation(BaseModel):
    id: str
    type: TaskType
    description: str
    priority: int = Field(default=1, ge=1, le=10)
    parameters: Dict[str, Any] = Field(default_factory=dict)
    mask: Optional[str] = None
    region: Optional[Dict[str, int]] = None


class ParsedInstruction(BaseModel):
    raw_instruction: str
    global_operations: List[EditOperation] = Field(default_factory=list)
    local_operations: List[EditOperation] = Field(default_factory=list)
    requires_mask: bool = False
    estimated_time: int = 30
    confidence: float = Field(default=0.9, ge=0, le=1)


class EditRequest(BaseModel):
    instruction: str = Field(..., min_length=1, max_length=1000)
    image_id: Optional[str] = None
    seed: Optional[int] = None
    strength: float = Field(default=0.75, ge=0, le=1)
    guidance_scale: float = Field(default=7.5, ge=1, le=20)


class TaskResponse(BaseModel):
    task_id: str
    status: TaskStatus
    message: str
    created_at: datetime
    estimated_completion: Optional[datetime] = None


class TaskProgress(BaseModel):
    task_id: str
    status: TaskStatus
    current_step: int
    total_steps: int
    progress: float
    message: str


class ImageEditResult(BaseModel):
    task_id: str
    image_url: str
    thumbnail_url: Optional[str] = None
    edit_history: List[Dict[str, Any]] = Field(default_factory=list)
    generated_prompts: List[str] = Field(default_factory=list)
    parameters: Dict[str, Any] = Field(default_factory=dict)


class ImageInfo(BaseModel):
    image_id: str
    filename: str
    width: int
    height: int
    size: int
    mime_type: str
    created_at: datetime
