"""表格 API 路由"""
import uuid
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.core.database import get_db
from app.schemas.paper import TableResponse
from app.tasks.paper_tasks import generate_single_table_task

router = APIRouter(prefix="/tables", tags=["tables"])


@router.post("/{table_id}/generate", response_model=TableResponse)
async def generate_table(
    table_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """AI 生成表格内容"""
    # 触发 Celery 任务
    generate_single_table_task.delay(str(table_id))
    
    # 返回当前状态
    from app.models.paper import Table
    result = await db.execute(
        select(Table).where(Table.id == table_id)
    )
    table = result.scalar_one_or_none()
    if not table:
        raise HTTPException(status_code=404, detail="表格不存在")
    
    return table


@router.patch("/{table_id}", response_model=TableResponse)
async def update_table(
    table_id: uuid.UUID,
    content: str,
    db: AsyncSession = Depends(get_db),
):
    """手动更新表格内容"""
    from app.models.paper import Table, TableStatus
    
    result = await db.execute(
        update(Table)
        .where(Table.id == table_id)
        .values(content=content, status=TableStatus.MANUAL)
        .returning(Table)
    )
    table = result.scalar_one_or_none()
    
    if not table:
        raise HTTPException(status_code=404, detail="表格不存在")
    
    await db.commit()
    return table
