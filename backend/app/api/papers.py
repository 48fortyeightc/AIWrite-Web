"""论文 API 路由"""
import uuid
import traceback
import os
import shutil
from pathlib import Path
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db
from app.models.paper import PaperStatus, FigStatus
from app.schemas.paper import (
    PaperCreate, PaperUpdate, PaperResponse, PaperListResponse,
    GenerateRequest, ExportRequest, SectionResponse, TaskResponse
)
from app.services.paper_service import paper_service
from app.tasks.paper_tasks import generate_outline_task, generate_draft_task, refine_content_task

router = APIRouter(prefix="/papers", tags=["papers"])

# 上传目录
UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)


@router.post("", response_model=PaperResponse, status_code=status.HTTP_201_CREATED)
async def create_paper(
    title: str = Form(...),
    topic: str = Form(...),
    keywords: Optional[str] = Form(None),
    target_word_count: int = Form(8000),
    language: str = Form("zh"),
    images: List[UploadFile] = File(default=[]),
    tables: List[UploadFile] = File(default=[]),
    db: AsyncSession = Depends(get_db),
):
    """创建新论文(支持文件上传)"""
    from app.models.paper import Figure, Table, TableStatus
    
    # 添加详细日志
    print(f"\n=== 收到创建论文请求 ===")
    print(f"title: {title}")
    print(f"topic: {topic}")
    print(f"keywords: {keywords}")
    print(f"target_word_count: {target_word_count}")
    print(f"language: {language}")
    print(f"images 数量: {len(images)}")
    print(f"tables 数量: {len(tables)}")
    
    try:
        # 创建论文记录
        data = PaperCreate(
            title=title,
            topic=topic,
            keywords=keywords,
            target_word_count=target_word_count,
            language=language,
        )
        paper = await paper_service.create_paper(db, data)
        paper_id = str(paper.id)
        
        # 创建论文专属上传目录
        paper_upload_dir = UPLOAD_DIR / paper_id
        paper_upload_dir.mkdir(exist_ok=True)
        
        # 保存图片文件
        for img in images:
            if not img.filename:
                continue
            
            # 保存文件
            file_path = paper_upload_dir / img.filename
            with open(file_path, "wb") as f:
                shutil.copyfileobj(img.file, f)
            
            # 创建 Figure 记录
            figure = Figure(
                paper_id=paper.id,
                figure_id=f"fig-{uuid.uuid4().hex[:8]}",
                caption=img.filename,
                image_path=str(file_path),
                fig_status=FigStatus.UPLOADED,
            )
            db.add(figure)
        
        # 保存表格文件
        for tbl in tables:
            if not tbl.filename:
                continue
            
            # 保存文件
            file_path = paper_upload_dir / tbl.filename
            with open(file_path, "wb") as f:
                shutil.copyfileobj(tbl.file, f)
            
            # 创建 Table 记录
            table = Table(
                paper_id=paper.id,
                table_id=f"tbl-{uuid.uuid4().hex[:8]}",
                caption=tbl.filename,
                file_path=str(file_path),
                table_status=TableStatus.PENDING,
            )
            db.add(table)
        
        await db.commit()
        
        # 重新加载以获取关联数据
        paper = await paper_service.get_paper(db, paper.id)
        return paper
        
    except Exception as e:
        print(f"Error creating paper: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


@router.get("", response_model=List[PaperListResponse])
async def list_papers(
    skip: int = 0,
    limit: int = 20,
    status: Optional[PaperStatus] = None,
    db: AsyncSession = Depends(get_db),
):
    """获取论文列表"""
    papers = await paper_service.get_papers(db, skip=skip, limit=limit, status=status)
    return papers


@router.get("/{paper_id}", response_model=PaperResponse)
async def get_paper(
    paper_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """获取论文详情"""
    paper = await paper_service.get_paper(db, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    return paper


@router.patch("/{paper_id}", response_model=PaperResponse)
async def update_paper(
    paper_id: uuid.UUID,
    data: PaperUpdate,
    db: AsyncSession = Depends(get_db),
):
    """更新论文"""
    paper = await paper_service.update_paper(db, paper_id, data)
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    return paper


@router.delete("/{paper_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_paper(
    paper_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """删除论文"""
    success = await paper_service.delete_paper(db, paper_id)
    if not success:
        raise HTTPException(status_code=404, detail="论文不存在")


@router.post("/{paper_id}/generate", response_model=TaskResponse)
async def generate_paper(
    paper_id: uuid.UUID,
    request: GenerateRequest,
    db: AsyncSession = Depends(get_db),
):
    """触发生成任务"""
    paper = await paper_service.get_paper(db, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    
    # 创建任务记录
    task = await paper_service.create_task(db, paper_id, request.step)
    await db.commit()
    
    # 转换 section_ids
    section_ids = [str(sid) for sid in request.section_ids] if request.section_ids else None
    
    # 触发 Celery 任务
    if request.step == "outline":
        celery_task = generate_outline_task.delay(str(paper_id), str(task.id))
    elif request.step == "draft":
        celery_task = generate_draft_task.delay(str(paper_id), str(task.id), section_ids)
    elif request.step == "refine":
        celery_task = refine_content_task.delay(str(paper_id), str(task.id), section_ids)
    else:
        raise HTTPException(status_code=400, detail="不支持的生成步骤")
    
    # 更新 celery task id
    task.celery_task_id = celery_task.id
    await db.commit()
    await db.refresh(task)
    
    return task


@router.post("/{paper_id}/generate/draft-parallel", response_model=TaskResponse)
async def generate_draft_parallel(
    paper_id: uuid.UUID,
    request: GenerateRequest,
    db: AsyncSession = Depends(get_db),
):
    """
    🚀 并行生成初稿 - 每个章节独立任务
    
    需要多个 Celery Worker 才能真正并行
    """
    from app.tasks.paper_tasks import generate_draft_parallel_task
    
    paper = await paper_service.get_paper(db, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    
    # 创建任务记录
    task = await paper_service.create_task(
        db, paper_id, "draft", description="并行生成初稿"
    )
    
    # 触发并行生成任务
    celery_task = generate_draft_parallel_task.delay(str(paper_id), str(task.id))
    
    # 更新 celery task id
    task.celery_task_id = celery_task.id
    await db.commit()
    await db.refresh(task)
    
    return task


@router.post("/{paper_id}/generate/draft-parallel", response_model=TaskResponse)
async def generate_draft_parallel(
    paper_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
):
    """
    🚀 并行生成所有章节初稿 (新增优化功能)
    
    使用多个 Celery Worker 并行生成章节,速度提升 5 倍
    """
    paper = await paper_service.get_paper(db, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    
    # 创建任务记录
    task = await paper_service.create_task(db, paper_id, "draft")
    await db.commit()
    
    # 触发并行生成任务
    from app.tasks.paper_tasks import generate_draft_parallel_task
    celery_task = generate_draft_parallel_task.delay(str(paper_id), str(task.id))
    
    # 更新 celery task id
    task.celery_task_id = celery_task.id
    await db.commit()
    await db.refresh(task)
    
    return task


@router.get("/{paper_id}/tasks", response_model=List[TaskResponse])
async def get_sections(
    paper_id: uuid.UUID,
    level: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
):
    """获取论文章节"""
    sections = await paper_service.get_paper_sections(db, paper_id, level=level)
    return sections


@router.post("/{paper_id}/export")
async def export_paper(
    paper_id: uuid.UUID,
    request: ExportRequest,
    db: AsyncSession = Depends(get_db),
):
    """导出论文"""
    from fastapi.responses import FileResponse
    from aiwrite.render.word import WordExporter
    from aiwrite.models import Paper as AIWritePaper, Section as AIWriteSection
    import tempfile
    import os
    
    paper = await paper_service.get_paper(db, paper_id)
    if not paper:
        raise HTTPException(status_code=404, detail="论文不存在")
    
    # 获取所有章节
    sections = await paper_service.get_paper_sections(db, paper_id)
    
    # 转换为AIWrite模型
    aiwrite_paper = AIWritePaper(
        title=paper.title,
        topic=paper.topic,
        keywords=paper.keywords.split(',') if paper.keywords else [],
        abstract=paper.abstract or "",
        target_word_count=paper.target_word_count,
    )
    
    # 获取图表数据
    from sqlalchemy import select
    from app.models.paper import Figure as WebFigure, Table as WebTable
    from aiwrite.models import Figure as AIWriteFigure, Table as AIWriteTable
    import os
    
    figures_result = await db.execute(select(WebFigure).filter(WebFigure.paper_id == paper_id))
    web_figures = figures_result.scalars().all()
    
    tables_result = await db.execute(select(WebTable).filter(WebTable.paper_id == paper_id))
    web_tables = tables_result.scalars().all()
    
    # 转换章节
    for section in sections:
        aiwrite_section = AIWriteSection(
            id=section.number,
            title=section.title,
            level=section.level,
        )
        # 使用draft作为draft_latex
        aiwrite_section.draft_latex = section.draft or ""
        
        # 添加该章节的图表
        for fig in web_figures:
            if fig.section_id == section.id:
                # 确定图片路径：优先使用image_path，如果是AI生成的图表则尝试找mermaid生成的图片
                image_path = fig.image_path
                
                # TODO: AI生成的图表动态渲染暂时禁用
                # Playwright在Python 3.13 Windows上有asyncio子进程问题
                # 目前AI生成的图表会显示为占位符
                pass
                
                aiwrite_fig = AIWriteFigure(
                    id=fig.figure_id or "",
                    caption=fig.caption or "",
                    path=image_path or "",
                    description=fig.description or "",
                )
                aiwrite_section.figures.append(aiwrite_fig)
        
        for tbl in web_tables:
            if tbl.section_id == section.id:
                aiwrite_tbl = AIWriteTable(
                    id=tbl.table_id or "",
                    caption=tbl.caption or "",
                    path=tbl.excel_path or "",
                    description=tbl.description or "",
                )
                aiwrite_section.tables.append(aiwrite_tbl)
        
        aiwrite_paper.sections.append(aiwrite_section)
    
    # 生成Word文件
    if request.format == "word":
        # 图片路径在数据库中是完整的相对路径(如 uploads/paper_id/1.png)
        # 不需要设置 images_base_path,或者设置为当前目录
        from pathlib import Path
        
        exporter = WordExporter(method="docx", images_base_path=Path("."))
        
        # 创建临时文件
        with tempfile.NamedTemporaryFile(delete=False, suffix=".docx") as tmp:
            output_path = tmp.name
        
        try:
            exporter.export(aiwrite_paper, output_path, use_final=False)
            
            # 返回文件下载
            from starlette.background import BackgroundTask
            
            def cleanup():
                if os.path.exists(output_path):
                    os.unlink(output_path)
            
            return FileResponse(
                path=output_path,
                filename=f"{paper.title}.docx",
                media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                background=BackgroundTask(cleanup)
            )
        except Exception as e:
            if os.path.exists(output_path):
                os.unlink(output_path)
            raise HTTPException(status_code=500, detail=f"导出失败: {str(e)}")
    else:
        raise HTTPException(status_code=400, detail="仅支持word格式")
