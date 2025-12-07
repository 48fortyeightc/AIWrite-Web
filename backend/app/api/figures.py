"""图表 API 路由"""
import uuid
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.schemas.paper import FigureResponse
from app.services.paper_service import paper_service
from app.tasks.paper_tasks import generate_single_figure_task

router = APIRouter(prefix="/figures", tags=["figures"])


@router.post("/{figure_id}/generate", response_model=FigureResponse)
async def generate_figure(
    figure_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """生成单个 AI 图表"""
    # 触发 Celery 任务
    generate_single_figure_task.delay(str(figure_id))
    
    # 返回当前状态
    from app.models.paper import Figure
    result = await db.execute(
        select(Figure).where(Figure.id == figure_id)
    )
    figure = result.scalar_one_or_none()
    if not figure:
        raise HTTPException(status_code=404, detail="图表不存在")
    
    return figure


@router.patch("/{figure_id}/section")
async def move_figure(
    figure_id: uuid.UUID,
    section_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """调整图片分配的章节"""
    from app.models.paper import Figure
    from sqlalchemy import select, update
    
    result = await db.execute(
        update(Figure)
        .where(Figure.id == figure_id)
        .values(section_id=section_id)
    )
    await db.commit()
    
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="图表不存在")
    
    return {"message": "图表位置已更新"}
