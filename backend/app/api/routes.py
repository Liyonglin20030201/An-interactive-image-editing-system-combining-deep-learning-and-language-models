import os
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional
from fastapi import (
    APIRouter,
    UploadFile,
    File,
    Form,
    HTTPException,
    BackgroundTasks,
    Query,
)
from fastapi.responses import FileResponse, JSONResponse
from loguru import logger

from app.config.settings import settings
from app.models.schemas import (
    EditRequest,
    TaskResponse,
    TaskProgress,
    ImageEditResult,
    ImageInfo,
    TaskStatus,
    ParsedInstruction,
)
from app.services.llm_service import LLMService
from app.services.task_scheduler import get_task_scheduler, TaskScheduler
from app.utils.helpers import (
    ensure_directory,
    save_image,
    load_image,
    generate_unique_id,
    create_timestamped_filename,
    image_to_base64,
)


router = APIRouter(prefix=settings.API_PREFIX)

llm_service = LLMService()


@router.on_event("startup")
async def startup_event():
    ensure_directory(settings.UPLOAD_DIR)
    ensure_directory(settings.OUTPUT_DIR)
    ensure_directory(settings.LOG_DIR)
    
    scheduler = get_task_scheduler()
    await scheduler.start()
    
    logger.info(f"Application started. API prefix: {settings.API_PREFIX}")


@router.on_event("shutdown")
async def shutdown_event():
    scheduler = get_task_scheduler()
    await scheduler.stop()
    logger.info("Application shutdown")


@router.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": settings.APP_VERSION,
        "device": settings.DEVICE,
    }


@router.get("/models/status")
async def get_models_status():
    return {
        "llm_provider": settings.LLM_PROVIDER,
        "llm_model": settings.OPENAI_MODEL,
        "llm_available": bool(settings.OPENAI_API_KEY),
        "diffusion_model": settings.DIFFUSION_MODEL,
        "gan_model": settings.GAN_MODEL,
        "device": settings.DEVICE,
    }


@router.post("/images/upload", response_model=ImageInfo)
async def upload_image(file: UploadFile = File(...)):
    if not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="File must be an image")
    
    allowed_types = ["image/jpeg", "image/png", "image/webp", "image/bmp"]
    if file.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported image type. Allowed: {allowed_types}"
        )
    
    image_id = generate_unique_id()
    extension = Path(file.filename).suffix or ".png"
    filename = f"{image_id}{extension}"
    
    upload_dir = ensure_directory(settings.UPLOAD_DIR)
    file_path = upload_dir / filename
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    try:
        image = load_image(str(file_path))
        width, height = image.size
    except Exception as e:
        os.unlink(file_path)
        raise HTTPException(status_code=400, detail=f"Invalid image file: {e}")
    
    file_size = file_path.stat().st_size
    
    return ImageInfo(
        image_id=image_id,
        filename=filename,
        width=width,
        height=height,
        size=file_size,
        mime_type=file.content_type,
        created_at=datetime.now(),
    )


@router.get("/images/{image_id}")
async def get_image(image_id: str, thumbnail: bool = Query(False, description="Get thumbnail version")):
    upload_dir = Path(settings.UPLOAD_DIR)
    output_dir = Path(settings.OUTPUT_DIR)
    
    file_path = None
    
    for ext in [".png", ".jpg", ".jpeg", ".webp", ".bmp"]:
        test_path = upload_dir / f"{image_id}{ext}"
        if test_path.exists():
            file_path = test_path
            break
        
        test_path = output_dir / f"{image_id}{ext}"
        if test_path.exists():
            file_path = test_path
            break
    
    if file_path is None:
        raise HTTPException(status_code=404, detail="Image not found")
    
    if thumbnail:
        try:
            from PIL import Image
            image = Image.open(file_path)
            image.thumbnail((256, 256))
            
            temp_dir = ensure_directory("temp/thumbnails")
            thumb_path = temp_dir / f"thumb_{image_id}.png"
            image.save(thumb_path, "PNG")
            
            return FileResponse(
                str(thumb_path),
                media_type="image/png"
            )
        except Exception as e:
            logger.warning(f"Failed to create thumbnail: {e}")
    
    media_type = "image/png" if file_path.suffix.lower() == ".png" else "image/jpeg"
    return FileResponse(str(file_path), media_type=media_type)


@router.delete("/images/{image_id}")
async def delete_image(image_id: str):
    upload_dir = Path(settings.UPLOAD_DIR)
    output_dir = Path(settings.OUTPUT_DIR)
    temp_dir = Path("temp/thumbnails")
    
    deleted = False
    
    for directory in [upload_dir, output_dir, temp_dir]:
        if directory.exists():
            for file_path in directory.glob(f"*{image_id}*"):
                if file_path.is_file():
                    file_path.unlink()
                    logger.info(f"Deleted image file: {file_path}")
                    deleted = True
    
    if not deleted:
        raise HTTPException(status_code=404, detail="Image not found")
    
    return {"message": "Image deleted successfully", "image_id": image_id}


@router.post("/edit/parse", response_model=ParsedInstruction)
async def parse_instruction(
    instruction: str = Form(..., description="Natural language edit instruction"),
    image_id: Optional[str] = Form(None, description="ID of the image to edit"),
):
    logger.info(f"Parsing instruction: {instruction}")
    
    image_context = None
    if image_id:
        upload_dir = Path(settings.UPLOAD_DIR)
        for ext in [".png", ".jpg", ".jpeg", ".webp", ".bmp"]:
            test_path = upload_dir / f"{image_id}{ext}"
            if test_path.exists():
                try:
                    from PIL import Image
                    with Image.open(test_path) as img:
                        image_context = {
                            "width": img.width,
                            "height": img.height,
                            "mode": img.mode,
                        }
                    break
                except:
                    pass
    
    parsed = await llm_service.parse_instruction(instruction, image_context)
    
    logger.info(f"Parsed instruction: {len(parsed.global_operations)} global, {len(parsed.local_operations)} local operations")
    
    return parsed


@router.post("/edit/submit", response_model=TaskResponse)
async def submit_edit_task(
    background_tasks: BackgroundTasks,
    instruction: str = Form(..., description="Natural language edit instruction"),
    image_id: Optional[str] = Form(None, description="ID of the image to edit"),
    mask_image_id: Optional[str] = Form(None, description="ID of the mask image for inpainting"),
    seed: Optional[int] = Form(None, description="Random seed for reproducibility"),
    strength: float = Form(0.75, ge=0, le=1, description="Transformation strength"),
    guidance_scale: float = Form(7.5, ge=1, le=20, description="Classifier-free guidance scale"),
):
    image_path = None
    if image_id:
        upload_dir = Path(settings.UPLOAD_DIR)
        for ext in [".png", ".jpg", ".jpeg", ".webp", ".bmp"]:
            test_path = upload_dir / f"{image_id}{ext}"
            if test_path.exists():
                image_path = str(test_path)
                break
    
    if not image_path and not instruction:
        raise HTTPException(
            status_code=400,
            detail="Either image_id or instruction must be provided"
        )
    
    mask_path = None
    if mask_image_id:
        upload_dir = Path(settings.UPLOAD_DIR)
        for ext in [".png", ".jpg", ".jpeg", ".webp", ".bmp"]:
            test_path = upload_dir / f"{mask_image_id}{ext}"
            if test_path.exists():
                mask_path = str(test_path)
                break
    
    image_context = None
    if image_path:
        try:
            from PIL import Image
            with Image.open(image_path) as img:
                image_context = {
                    "width": img.width,
                    "height": img.height,
                    "mode": img.mode,
                }
        except:
            pass
    
    parsed = await llm_service.parse_instruction(instruction, image_context)
    
    scheduler = get_task_scheduler()
    
    additional_params = {
        "seed": seed,
        "strength": strength,
        "guidance_scale": guidance_scale,
    }
    
    task_response = await scheduler.submit_task(
        parsed_instruction=parsed,
        image_path=image_path,
        mask_path=mask_path,
        additional_params=additional_params,
    )
    
    return task_response


@router.get("/tasks/{task_id}", response_model=TaskProgress)
async def get_task_status(task_id: str):
    scheduler = get_task_scheduler()
    status = scheduler.get_task_status(task_id)
    
    if status is None:
        raise HTTPException(status_code=404, detail="Task not found")
    
    return status


@router.get("/tasks/{task_id}/result")
async def get_task_result(task_id: str):
    scheduler = get_task_scheduler()
    task = scheduler.get_task_result(task_id)
    
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    
    if task["status"] != TaskStatus.COMPLETED:
        raise HTTPException(
            status_code=400,
            detail=f"Task not completed. Current status: {task['status'].value}"
        )
    
    result = task.get("result", {})
    final_image_path = result.get("final_image")
    edit_history = result.get("edit_history", [])
    
    response_data = {
        "task_id": task_id,
        "status": task["status"].value,
        "edit_history": edit_history,
        "generated_prompts": [],
        "parameters": task.get("additional_params", {}),
    }
    
    if final_image_path and os.path.exists(final_image_path):
        image_name = Path(final_image_path).stem
        response_data["image_url"] = f"{settings.API_PREFIX}/images/{image_name}"
        response_data["thumbnail_url"] = f"{settings.API_PREFIX}/images/{image_name}?thumbnail=true"
        
        try:
            image = load_image(final_image_path)
            response_data["image_base64"] = image_to_base64(image)
        except:
            pass
    
    return JSONResponse(content=response_data)


@router.post("/tasks/{task_id}/cancel")
async def cancel_task(task_id: str):
    scheduler = get_task_scheduler()
    success = scheduler.cancel_task(task_id)
    
    if not success:
        raise HTTPException(
            status_code=400,
            detail="Task cannot be cancelled (not found or already completed)"
        )
    
    return {"message": "Task cancelled successfully", "task_id": task_id}


@router.get("/tasks")
async def list_tasks(
    status: Optional[TaskStatus] = Query(None, description="Filter by task status"),
    limit: int = Query(20, ge=1, le=100, description="Maximum number of tasks to return"),
):
    scheduler = get_task_scheduler()
    
    tasks = []
    task_count = 0
    
    for task_id, task_data in scheduler._tasks.items():
        if task_count >= limit:
            break
        
        if status and task_data["status"] != status:
            continue
        
        tasks.append({
            "task_id": task_id,
            "status": task_data["status"].value,
            "progress": task_data["progress"],
            "current_step": task_data["current_step"],
            "total_steps": task_data["total_steps"],
            "created_at": task_data["created_at"].isoformat() if task_data["created_at"] else None,
            "updated_at": task_data["updated_at"].isoformat() if task_data["updated_at"] else None,
            "instruction": task_data["parsed_instruction"].raw_instruction if task_data.get("parsed_instruction") else None,
        })
        task_count += 1
    
    return {
        "total": len(scheduler._tasks),
        "count": len(tasks),
        "active_count": scheduler.get_active_tasks_count(),
        "tasks": tasks,
    }
