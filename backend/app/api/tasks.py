"""任务 API 路由"""
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from celery.result import AsyncResult
from app.core.database import get_db
from app.core.celery_app import celery_app
from app.schemas.paper import TaskResponse
from app.services.paper_service import paper_service

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("/{task_id}", response_model=TaskResponse)
async def get_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """获取任务状态"""
    task = await paper_service.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    return task


@router.post("/{task_id}/cancel")
async def cancel_task(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """取消任务"""
    task = await paper_service.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    if task.celery_task_id:
        # 撤销 Celery 任务
        celery_app.control.revoke(task.celery_task_id, terminate=True)
    
    from app.models.paper import TaskStatus
    await paper_service.update_task_progress(
        db, task_id, task.progress, "任务已取消", TaskStatus.FAILED
    )
    await db.commit()
    
    return {"message": "任务已取消"}


@router.get("/{task_id}/result")
async def get_task_result(
    task_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """获取任务结果"""
    task = await paper_service.get_task(db, task_id)
    if not task:
        raise HTTPException(status_code=404, detail="任务不存在")
    
    result = None
    if task.celery_task_id:
        async_result = AsyncResult(task.celery_task_id, app=celery_app)
        if async_result.ready():
            try:
                result = async_result.get(timeout=1)
            except Exception as e:
                result = {"error": str(e)}
    
    return {
        "task_id": str(task_id),
        "status": task.status.value,
        "progress": task.progress,
        "message": task.message,
        "error": task.error,
        "result": result or task.result,
    }
