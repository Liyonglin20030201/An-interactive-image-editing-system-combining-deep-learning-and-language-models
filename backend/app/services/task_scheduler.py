import asyncio
from datetime import datetime
from typing import Dict, Any, Optional, List
from concurrent.futures import ThreadPoolExecutor
from loguru import logger

from app.config.settings import settings
from app.models.schemas import (
    TaskStatus,
    TaskResponse,
    TaskProgress,
    ParsedInstruction,
    EditOperation,
    ImageEditResult
)
from app.utils.helpers import generate_unique_id


class TaskScheduler:
    def __init__(self):
        self._tasks: Dict[str, Dict[str, Any]] = {}
        self._task_queue: asyncio.Queue = asyncio.Queue()
        self._executor = ThreadPoolExecutor(max_workers=2)
        self._processing = False
        self._max_tasks = settings.MAX_TASKS
    
    async def start(self):
        if not self._processing:
            self._processing = True
            asyncio.create_task(self._process_queue())
            logger.info("Task scheduler started")
    
    async def stop(self):
        self._processing = False
        self._executor.shutdown(wait=True)
        logger.info("Task scheduler stopped")
    
    async def submit_task(
        self,
        parsed_instruction: ParsedInstruction,
        image_path: Optional[str] = None,
        mask_path: Optional[str] = None,
        additional_params: Optional[Dict[str, Any]] = None
    ) -> TaskResponse:
        task_id = generate_unique_id()
        
        all_operations = (
            parsed_instruction.global_operations + 
            parsed_instruction.local_operations
        )
        all_operations.sort(key=lambda x: x.priority, reverse=True)
        
        task_data = {
            "task_id": task_id,
            "status": TaskStatus.PENDING,
            "parsed_instruction": parsed_instruction,
            "operations": all_operations,
            "current_operation_index": 0,
            "image_path": image_path,
            "mask_path": mask_path,
            "additional_params": additional_params or {},
            "progress": 0.0,
            "current_step": 0,
            "total_steps": len(all_operations),
            "created_at": datetime.now(),
            "updated_at": datetime.now(),
            "result": None,
            "error": None,
            "edit_history": [],
        }
        
        self._tasks[task_id] = task_data
        await self._task_queue.put(task_id)
        
        logger.info(f"Task {task_id} submitted with {len(all_operations)} operations")
        
        return TaskResponse(
            task_id=task_id,
            status=TaskStatus.PENDING,
            message="任务已提交，正在等待处理",
            created_at=task_data["created_at"],
            estimated_completion=None
        )
    
    def get_task_status(self, task_id: str) -> Optional[TaskProgress]:
        if task_id not in self._tasks:
            return None
        
        task = self._tasks[task_id]
        return TaskProgress(
            task_id=task_id,
            status=task["status"],
            current_step=task["current_step"],
            total_steps=task["total_steps"],
            progress=task["progress"],
            message=f"正在处理第 {task['current_step'] + 1}/{task['total_steps']} 步操作"
            if task["status"] == TaskStatus.PROCESSING
            else self._get_status_message(task)
        )
    
    def get_task_result(self, task_id: str) -> Optional[Dict[str, Any]]:
        if task_id not in self._tasks:
            return None
        return self._tasks[task_id]
    
    def cancel_task(self, task_id: str) -> bool:
        if task_id not in self._tasks:
            return False
        
        task = self._tasks[task_id]
        if task["status"] in [TaskStatus.PENDING, TaskStatus.PROCESSING]:
            task["status"] = TaskStatus.CANCELLED
            task["updated_at"] = datetime.now()
            logger.info(f"Task {task_id} cancelled")
            return True
        return False
    
    async def _process_queue(self):
        while self._processing:
            try:
                task_id = await asyncio.wait_for(
                    self._task_queue.get(),
                    timeout=1.0
                )
                await self._process_task(task_id)
                self._task_queue.task_done()
            except asyncio.TimeoutError:
                continue
            except Exception as e:
                logger.error(f"Error in task queue processing: {e}")
    
    async def _process_task(self, task_id: str):
        if task_id not in self._tasks:
            logger.warning(f"Task {task_id} not found in task list")
            return
        
        task = self._tasks[task_id]
        
        if task["status"] == TaskStatus.CANCELLED:
            logger.info(f"Task {task_id} was cancelled, skipping")
            return
        
        task["status"] = TaskStatus.PROCESSING
        task["updated_at"] = datetime.now()
        logger.info(f"Starting processing task {task_id}")
        
        try:
            current_image = task["image_path"]
            
            for idx, operation in enumerate(task["operations"]):
                if task["status"] == TaskStatus.CANCELLED:
                    logger.info(f"Task {task_id} cancelled during processing")
                    break
                
                task["current_step"] = idx
                task["progress"] = idx / task["total_steps"]
                task["updated_at"] = datetime.now()
                
                logger.info(
                    f"Processing operation {idx + 1}/{task['total_steps']}: "
                    f"{operation.type.value} - {operation.description}"
                )
                
                result = await self._execute_operation(
                    operation,
                    current_image,
                    task.get("mask_path"),
                    task["additional_params"]
                )
                
                task["edit_history"].append({
                    "operation": operation.model_dump(),
                    "timestamp": datetime.now().isoformat(),
                    "input_image": current_image,
                    "output_image": result.get("output_path"),
                })
                
                if result.get("output_path"):
                    current_image = result["output_path"]
                
                task["progress"] = (idx + 1) / task["total_steps"]
                task["updated_at"] = datetime.now()
            
            if task["status"] != TaskStatus.CANCELLED:
                task["status"] = TaskStatus.COMPLETED
                task["result"] = {
                    "final_image": current_image,
                    "edit_history": task["edit_history"],
                }
                task["progress"] = 1.0
                logger.info(f"Task {task_id} completed successfully")
        
        except Exception as e:
            task["status"] = TaskStatus.FAILED
            task["error"] = str(e)
            task["updated_at"] = datetime.now()
            logger.error(f"Task {task_id} failed: {e}")
            import traceback
            traceback.print_exc()
    
    async def _execute_operation(
        self,
        operation: EditOperation,
        image_path: Optional[str],
        mask_path: Optional[str],
        params: Dict[str, Any]
    ) -> Dict[str, Any]:
        from app.services.image_editor import ImageEditorService
        
        editor = ImageEditorService()
        
        result = await editor.execute_edit_operation(
            operation=operation,
            image_path=image_path,
            mask_path=mask_path,
            **params
        )
        
        return result
    
    def _get_status_message(self, task: Dict[str, Any]) -> str:
        status = task["status"]
        if status == TaskStatus.PENDING:
            return "任务正在等待处理"
        elif status == TaskStatus.COMPLETED:
            return "任务已完成"
        elif status == TaskStatus.FAILED:
            return f"任务失败: {task.get('error', '未知错误')}"
        elif status == TaskStatus.CANCELLED:
            return "任务已取消"
        return "未知状态"
    
    def get_active_tasks_count(self) -> int:
        return sum(
            1 for task in self._tasks.values()
            if task["status"] in [TaskStatus.PENDING, TaskStatus.PROCESSING]
        )
    
    def cleanup_completed_tasks(self, max_age_hours: int = 24):
        from datetime import timedelta
        
        now = datetime.now()
        tasks_to_remove = []
        
        for task_id, task in self._tasks.items():
            if task["status"] in [TaskStatus.COMPLETED, TaskStatus.FAILED, TaskStatus.CANCELLED]:
                age = now - task["updated_at"]
                if age > timedelta(hours=max_age_hours):
                    tasks_to_remove.append(task_id)
        
        for task_id in tasks_to_remove:
            del self._tasks[task_id]
            logger.info(f"Cleaned up task {task_id}")
        
        if tasks_to_remove:
            logger.info(f"Cleaned up {len(tasks_to_remove)} completed tasks")


_scheduler_instance: Optional[TaskScheduler] = None


def get_task_scheduler() -> TaskScheduler:
    global _scheduler_instance
    if _scheduler_instance is None:
        _scheduler_instance = TaskScheduler()
    return _scheduler_instance
