"""论文服务模块"""
import uuid
from typing import Optional, List
from datetime import datetime
from sqlalchemy import select, update, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.models.paper import Paper, Section, Figure, Task, PaperStatus, TaskStatus
from app.schemas.paper import PaperCreate, PaperUpdate, SectionUpdate


class PaperService:
    """论文 CRUD 服务"""
    
    # ========== Paper CRUD ==========
    
    async def create_paper(self, db: AsyncSession, data: PaperCreate) -> Paper:
        """创建论文"""
        paper = Paper(
            title=data.title,
            topic=data.topic,
            keywords=data.keywords,
            target_word_count=data.target_word_count,
            config=data.config,
            status=PaperStatus.DRAFT,
        )
        db.add(paper)
        await db.flush()
        
        # 使用 selectinload 重新查询以加载关系
        result = await db.execute(
            select(Paper)
            .options(
                selectinload(Paper.sections),
                selectinload(Paper.figures),
                selectinload(Paper.tables),
            )
            .where(Paper.id == paper.id)
        )
        return result.scalar_one()
    
    async def get_paper(self, db: AsyncSession, paper_id: uuid.UUID) -> Optional[Paper]:
        """获取论文详情（含章节和图表）"""
        result = await db.execute(
            select(Paper)
            .options(
                selectinload(Paper.sections),
                selectinload(Paper.figures),
                selectinload(Paper.tables),
            )
            .where(Paper.id == paper_id)
        )
        return result.scalar_one_or_none()
    
    async def get_papers(
        self, 
        db: AsyncSession, 
        skip: int = 0, 
        limit: int = 20,
        status: Optional[PaperStatus] = None,
    ) -> List[Paper]:
        """获取论文列表"""
        query = select(Paper).order_by(Paper.updated_at.desc())
        if status:
            query = query.where(Paper.status == status)
        query = query.offset(skip).limit(limit)
        result = await db.execute(query)
        return list(result.scalars().all())
    
    async def update_paper(
        self, 
        db: AsyncSession, 
        paper_id: uuid.UUID, 
        data: PaperUpdate
    ) -> Optional[Paper]:
        """更新论文"""
        paper = await self.get_paper(db, paper_id)
        if not paper:
            return None
        
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(paper, key, value)
        
        paper.updated_at = datetime.utcnow()
        await db.flush()
        await db.refresh(paper)
        return paper
    
    async def delete_paper(self, db: AsyncSession, paper_id: uuid.UUID) -> bool:
        """删除论文"""
        result = await db.execute(
            delete(Paper).where(Paper.id == paper_id)
        )
        return result.rowcount > 0
    
    async def update_paper_status(
        self, 
        db: AsyncSession, 
        paper_id: uuid.UUID, 
        status: PaperStatus
    ):
        """更新论文状态"""
        await db.execute(
            update(Paper)
            .where(Paper.id == paper_id)
            .values(status=status, updated_at=datetime.utcnow())
        )
    
    # ========== Section CRUD ==========
    
    async def create_sections(
        self, 
        db: AsyncSession, 
        paper_id: uuid.UUID, 
        sections_data: List[dict]
    ) -> List[Section]:
        """批量创建章节"""
        sections = []
        for data in sections_data:
            section = Section(
                paper_id=paper_id,
                number=data["number"],
                title=data["title"],
                level=data["level"],
                order=data["order"],
                outline=data.get("outline"),
                target_words=data.get("target_words", 0),
                parent_id=data.get("parent_id"),
            )
            sections.append(section)
            db.add(section)
        
        await db.flush()
        for section in sections:
            await db.refresh(section)
        return sections
    
    async def get_section(
        self, 
        db: AsyncSession, 
        section_id: uuid.UUID
    ) -> Optional[Section]:
        """获取章节"""
        result = await db.execute(
            select(Section).where(Section.id == section_id)
        )
        return result.scalar_one_or_none()
    
    async def get_paper_sections(
        self, 
        db: AsyncSession, 
        paper_id: uuid.UUID,
        level: Optional[int] = None,
    ) -> List[Section]:
        """获取论文的所有章节"""
        query = select(Section).where(Section.paper_id == paper_id).order_by(Section.order)
        if level is not None:
            query = query.where(Section.level == level)
        result = await db.execute(query)
        return list(result.scalars().all())
    
    async def update_section(
        self, 
        db: AsyncSession, 
        section_id: uuid.UUID, 
        data: SectionUpdate
    ) -> Optional[Section]:
        """更新章节内容"""
        section = await self.get_section(db, section_id)
        if not section:
            return None
        
        update_data = data.model_dump(exclude_unset=True)
        for key, value in update_data.items():
            setattr(section, key, value)
        
        # 更新实际字数
        content = data.refined or data.draft or data.final
        if content:
            section.actual_words = len(content)
            if data.draft:
                section.is_draft_done = True
            if data.refined:
                section.is_refined_done = True
        
        section.updated_at = datetime.utcnow()
        await db.flush()
        await db.refresh(section)
        return section
    
    async def clear_sections(self, db: AsyncSession, paper_id: uuid.UUID):
        """清空论文的所有章节"""
        await db.execute(
            delete(Section).where(Section.paper_id == paper_id)
        )
    
    # ========== Figure CRUD ==========
    
    async def create_figures(
        self, 
        db: AsyncSession, 
        paper_id: uuid.UUID, 
        figures_data: List[dict]
    ) -> List[Figure]:
        """批量创建图表"""
        figures = []
        for data in figures_data:
            figure = Figure(
                paper_id=paper_id,
                section_id=data.get("section_id"),
                figure_id=data["figure_id"],
                caption=data["caption"],
                figure_type=data.get("figure_type", "flowchart"),
                mermaid_code=data.get("mermaid_code"),
            )
            figures.append(figure)
            db.add(figure)
        
        await db.flush()
        for figure in figures:
            await db.refresh(figure)
        return figures
    
    async def get_paper_figures(
        self, 
        db: AsyncSession, 
        paper_id: uuid.UUID
    ) -> List[Figure]:
        """获取论文的所有图表"""
        result = await db.execute(
            select(Figure).where(Figure.paper_id == paper_id)
        )
        return list(result.scalars().all())
    
    async def update_figure(
        self, 
        db: AsyncSession, 
        figure_id: uuid.UUID,
        mermaid_code: Optional[str] = None,
        image_path: Optional[str] = None,
    ) -> Optional[Figure]:
        """更新图表"""
        result = await db.execute(
            select(Figure).where(Figure.id == figure_id)
        )
        figure = result.scalar_one_or_none()
        if not figure:
            return None
        
        if mermaid_code:
            figure.mermaid_code = mermaid_code
        if image_path:
            figure.image_path = image_path
        
        figure.updated_at = datetime.utcnow()
        await db.flush()
        await db.refresh(figure)
        return figure
    
    # ========== Task CRUD ==========
    
    async def create_task(
        self, 
        db: AsyncSession, 
        paper_id: uuid.UUID,
        task_type: str,
        celery_task_id: Optional[str] = None,
    ) -> Task:
        """创建任务"""
        task = Task(
            paper_id=paper_id,
            task_type=task_type,
            celery_task_id=celery_task_id,
            status=TaskStatus.PENDING,
        )
        db.add(task)
        await db.flush()
        await db.refresh(task)
        return task
    
    async def get_task(self, db: AsyncSession, task_id: uuid.UUID) -> Optional[Task]:
        """获取任务"""
        result = await db.execute(
            select(Task).where(Task.id == task_id)
        )
        return result.scalar_one_or_none()
    
    async def get_task_by_celery_id(
        self, 
        db: AsyncSession, 
        celery_task_id: str
    ) -> Optional[Task]:
        """通过 Celery 任务 ID 获取任务"""
        result = await db.execute(
            select(Task).where(Task.celery_task_id == celery_task_id)
        )
        return result.scalar_one_or_none()
    
    async def update_task_progress(
        self,
        db: AsyncSession,
        task_id: uuid.UUID,
        progress: int,
        message: Optional[str] = None,
        status: Optional[TaskStatus] = None,
        paper_id: Optional[uuid.UUID] = None,
        step: Optional[str] = None,
    ):
        """更新任务进度"""
        update_values = {
            "progress": progress,
            "message": message,
        }
        if status:
            update_values["status"] = status
            if status == TaskStatus.RUNNING:
                update_values["started_at"] = datetime.utcnow()
            elif status in (TaskStatus.COMPLETED, TaskStatus.FAILED):
                update_values["completed_at"] = datetime.utcnow()
        
        await db.execute(
            update(Task)
            .where(Task.id == task_id)
            .values(**update_values)
        )
        
        # 发布进度到 Redis(如果提供了 paper_id)
        if paper_id:
            try:
                from app.core.redis import publish_progress
                await publish_progress(
                    paper_id=str(paper_id),
                    task_id=str(task_id),
                    progress=progress,
                    message=message or "",
                    status=status.value if status else "running",
                    step=step,
                )
            except Exception as e:
                # Redis 不可用时记录日志但不中断任务
                print(f"[Redis Publish Error] Failed to publish progress for paper {paper_id}: {e}")
                # 不打印完整堆栈,避免日志过多
                pass
    
    async def fail_task(
        self,
        db: AsyncSession,
        task_id: uuid.UUID,
        error: str,
    ):
        """标记任务失败"""
        await db.execute(
            update(Task)
            .where(Task.id == task_id)
            .values(
                status=TaskStatus.FAILED,
                error=error,
                completed_at=datetime.utcnow(),
            )
        )
    
    # ========== 统计 ==========
    
    async def calculate_word_count(self, db: AsyncSession, paper_id: uuid.UUID) -> int:
        """计算论文总字数"""
        sections = await self.get_paper_sections(db, paper_id)
        total = 0
        for section in sections:
            content = section.refined or section.draft or ""
            total += len(content)
        
        # 更新论文字数
        await db.execute(
            update(Paper)
            .where(Paper.id == paper_id)
            .values(word_count=total)
        )
        return total


# 单例
paper_service = PaperService()
