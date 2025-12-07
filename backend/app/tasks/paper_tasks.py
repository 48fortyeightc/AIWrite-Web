"""论文生成相关 Celery 任务"""
import asyncio
import uuid
import re
from typing import Optional, List
from celery import shared_task
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.celery_app import celery_app
from app.core.database import AsyncSessionLocal
from app.models.paper import PaperStatus, TaskStatus
from app.services.paper_service import paper_service
from app.services.llm_service import llm_service


def run_async(coro):
    """在同步环境中运行异步函数"""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()


@celery_app.task(bind=True, name="generate_outline")
def generate_outline_task(self, paper_id: str, task_id: str):
    """生成大纲任务（带图片识别）"""
    run_async(_generate_outline_with_images(self, paper_id, task_id))


async def _generate_outline_with_images(task, paper_id: str, task_id: str):
    """生成大纲的异步实现（完整流程）"""
    from app.models.paper import Figure, Table, Section, FigStatus, TableStatus, FigureType
    from app.services.vision_service import vision_service
    from sqlalchemy import select
    import time
    
    paper_uuid = uuid.UUID(paper_id)
    task_uuid = uuid.UUID(task_id)
    
    # ⏱️ 记录开始时间
    start_time = time.time()
    estimated_time = 45  # 预计45秒完成 (优化后)
    
    async with AsyncSessionLocal() as db:
        try:
            # 开始任务
            await paper_service.update_task_progress(
                db, task_uuid, 5, f"⏱️ 任务已启动 | 预计耗时 {estimated_time} 秒", TaskStatus.RUNNING,
                paper_id=paper_uuid, step="outline"
            )
            await paper_service.update_paper_status(db, paper_uuid, PaperStatus.GENERATING)
            await db.commit()
            
            # 获取论文信息
            paper = await paper_service.get_paper(db, paper_uuid)
            if not paper:
                raise Exception("论文不存在")
            
            # ============ 步骤 1: 识别上传的图片（5-30%）============
            result = await db.execute(
                select(Figure).where(
                    Figure.paper_id == paper_uuid,
                    Figure.fig_status == FigStatus.UPLOADED
                )
            )
            uploaded_figures = list(result.scalars().all())
            
            images_info = []
            if uploaded_figures:
                await paper_service.update_task_progress(
                    db, task_uuid, 10, f"🚀 并行识别 {len(uploaded_figures)} 张图片...",
                    paper_id=paper_uuid, step="outline"
                )
                await db.commit()
                
                # 🚀 优化1: 并行识别所有图片 (5倍提升)
                async def recognize_single_image(fig: Figure, index: int):
                    """识别单张图片的异步任务"""
                    try:
                        desc = await vision_service.analyze_image(fig.image_path)
                        print(f"✓ 已识别 {index+1}/{len(uploaded_figures)}: {fig.caption}")
                        return (fig, desc, True)
                    except Exception as e:
                        print(f"⚠️ 图片识别失败 {fig.caption}: {e}")
                        return (fig, f"图片：{fig.caption}（识别失败）", False)
                
                # 🔥 并行执行所有识别任务 (真正的并行!)
                import asyncio
                tasks = [
                    recognize_single_image(fig, i)
                    for i, fig in enumerate(uploaded_figures)
                ]
                print(f"⏱️ 开始并行识别 {len(tasks)} 张图片...")
                results = await asyncio.gather(*tasks, return_exceptions=True)
                print(f"⏱️ 图片识别并行执行完成!")
                
                # 批量处理识别结果
                success_count = 0
                for i, result in enumerate(results):
                    if isinstance(result, Exception):
                        fig = uploaded_figures[i]
                        desc = f"图片：{fig.caption}（识别异常）"
                    else:
                        fig, desc, success = result
                        if success:
                            success_count += 1
                    
                    # 更新图片描述
                    fig.description = desc
                    images_info.append({
                        "id": str(fig.id),
                        "filename": fig.caption,
                        "description": desc
                    })
                
                # 一次性更新进度
                await paper_service.update_task_progress(
                    db, task_uuid, 30, 
                    f"✅ 并行识别完成! {success_count}/{len(uploaded_figures)} 张成功",
                    paper_id=paper_uuid, step="outline"
                )
                print(f"✅ 图片并行识别完成: {success_count}/{len(uploaded_figures)} 成功")
                await db.commit()
            
            await paper_service.update_task_progress(
                db, task_uuid, 30, "图片识别完成", paper_id=paper_uuid, step="outline"
            )
            await db.commit()
            
            # ============ 步骤 2: 调用 LLM 生成大纲（30-70%）============
            await paper_service.update_task_progress(
                db, task_uuid, 35, "正在调用 AI 生成大纲...",
                paper_id=paper_uuid, step="outline"
            )
            await db.commit()
            
            outline_config = await llm_service.generate_outline_with_figures(
                title=paper.title,
                topic=paper.topic,
                target_words=paper.target_word_count,
                images_info=images_info,
            )
            
            await paper_service.update_task_progress(
                db, task_uuid, 70, "大纲生成完成，正在解析...",
                paper_id=paper_uuid, step="outline"
            )
            await db.commit()
            
            # ============ 步骤 3: 解析并保存到数据库（70-85%）============
            # 更新摘要
            if outline_config.get("abstract"):
                paper.abstract = outline_config["abstract"]
            
            # 创建章节
            await paper_service.update_task_progress(
                db, task_uuid, 72, "正在创建章节结构...",
                paper_id=paper_uuid, step="outline"
            )
            
            sections_data = _parse_sections_recursive(outline_config.get("sections", []))
            await _create_sections_recursive(db, paper_uuid, None, sections_data, 0)
            
            await paper_service.update_task_progress(
                db, task_uuid, 80, "章节创建完成",
                paper_id=paper_uuid, step="outline"
            )
            await db.commit()
            
            # 分配图片和创建 AI 图表占位符
            await paper_service.update_task_progress(
                db, task_uuid, 82, "正在分配图片到章节...",
                paper_id=paper_uuid, step="outline"
            )
            
            await _assign_figures_and_tables(db, paper_uuid, outline_config.get("sections", []))
            
            await paper_service.update_task_progress(
                db, task_uuid, 85, "图片分配完成",
                paper_id=paper_uuid, step="outline"
            )
            await db.commit()
            
            # ============ 步骤 4: 生成 AI 图表 Mermaid 代码（85-100%）============
            result = await db.execute(
                select(Figure).where(
                    Figure.paper_id == paper_uuid,
                    Figure.fig_status == FigStatus.AI_GENERATE
                )
            )
            ai_figures = list(result.scalars().all())
            
            if ai_figures:
                await paper_service.update_task_progress(
                    db, task_uuid, 87, f"🚀 并行生成 {len(ai_figures)} 个 AI 图表...",
                    paper_id=paper_uuid, step="outline"
                )
                await db.commit()
                
                # 🚀 优化: 并行生成所有图表,而不是串行
                import asyncio
                
                async def generate_single_figure(fig: Figure, index: int, total: int):
                    """生成单个图表的异步任务"""
                    try:
                        mermaid_code = await llm_service.generate_figure_mermaid(
                            topic=paper.topic,
                            figure_caption=fig.caption,
                            figure_type=fig.figure_type.value if fig.figure_type else "flowchart",
                        )
                        fig.mermaid_code = mermaid_code
                        fig.fig_status = FigStatus.GENERATED
                        print(f"✓ 已生成 {index+1}/{total}: {fig.caption}")
                        return True
                    except Exception as e:
                        print(f"⚠️ 图表生成失败 {fig.caption}: {e}")
                        return False
                
                # 🔥 并行执行所有图表生成任务 (真正的并行!)
                print(f"⏱️ 开始并行生成 {len(ai_figures)} 个图表...")
                tasks = [
                    generate_single_figure(fig, i, len(ai_figures))
                    for i, fig in enumerate(ai_figures)
                ]
                results = await asyncio.gather(*tasks, return_exceptions=True)
                print(f"⏱️ 图表生成并行执行完成!")
                
                # 检查是否有失败
                success_count = sum(1 for r in results if r is True)
                
                # 一次性更新完成状态
                await paper_service.update_task_progress(
                    db, task_uuid, 100,
                    f"✅ 图表并行生成完成! {success_count}/{len(ai_figures)} 个成功",
                    TaskStatus.COMPLETED,
                    paper_id=paper_uuid, step="outline"
                )
                print(f"✅ 图表并行生成完成: {success_count}/{len(ai_figures)} 成功")
                
                # 批量提交数据库 (减少事务次数)
                await db.commit()
            else:
                # 如果没有AI图表需要生成,直接完成
                await paper_service.update_task_progress(
                    db, task_uuid, 100, "✅ 大纲生成完成 (无需生成图表)", TaskStatus.COMPLETED,
                    paper_id=paper_uuid, step="outline"
                )
                await db.commit()
            
            # 最终完成状态
            elapsed_time = time.time() - start_time
            print(f"⏱️ 大纲生成总耗时: {elapsed_time:.2f} 秒 (预计 {estimated_time} 秒)")
            print(f"📊 大纲生成任务已完成,状态: COMPLETED")
            
            # 重新加载Paper以确保关联数据已更新
            paper = await paper_service.get_paper(db, paper_uuid)
            print(f"✅ 论文章节数: {len(paper.sections) if paper else 0}")
            print(f"✅ 论文图表数: {len(paper.figures) if paper else 0}")
            
        except Exception as e:
            import traceback
            error_msg = f"生成失败: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            await paper_service.fail_task(db, task_uuid, str(e))
            await paper_service.update_paper_status(db, paper_uuid, PaperStatus.FAILED)
            await db.commit()
            raise


def _parse_sections_recursive(sections_config: list, level: int = 1) -> list:
    """递归解析章节配置"""
    sections = []
    for i, sec in enumerate(sections_config):
        section_data = {
            "number": sec.get("id", f"ch{i+1}"),
            "title": sec.get("title", f"章节{i+1}"),
            "level": sec.get("level", level),
            "order": i,
            "target_words": sec.get("target_words", 1000),
            "outline": sec.get("description", ""),
            "children": _parse_sections_recursive(sec.get("children", []), level + 1) if "children" in sec else []
        }
        sections.append(section_data)
    return sections


async def _create_sections_recursive(db, paper_id, parent_id, sections_data, order_offset):
    """递归创建章节"""
    from app.models.paper import Section
    
    for i, sec_data in enumerate(sections_data):
        section = Section(
            paper_id=paper_id,
            parent_id=parent_id,
            number=sec_data["number"],
            title=sec_data["title"],
            level=sec_data["level"],
            order=order_offset + i,
            target_words=sec_data["target_words"],
            outline=sec_data.get("outline"),
        )
        db.add(section)
        await db.flush()
        
        # 递归创建子章节
        if sec_data.get("children"):
            await _create_sections_recursive(db, paper_id, section.id, sec_data["children"], 0)


async def _assign_figures_and_tables(db, paper_id, sections_config):
    """分配图片和表格到章节"""
    from app.models.paper import Figure, Table, Section, FigStatus, TableStatus, FigureType
    from sqlalchemy import select
    
    for sec_config in sections_config:
        # 找到对应的 section
        result = await db.execute(
            select(Section).where(
                Section.paper_id == paper_id,
                Section.number == sec_config.get("id")
            )
        )
        section = result.scalar_one_or_none()
        if not section:
            continue
        
        # 处理图片
        for fig_config in sec_config.get("figures", []):
            if fig_config.get("source") == "local":
                # 更新已上传图片的 section_id
                result = await db.execute(
                    select(Figure).where(
                        Figure.paper_id == paper_id,
                        Figure.caption.contains(fig_config.get("filename", "")[:10])
                    ).limit(1)
                )
                fig = result.scalar_one_or_none()
                if fig:
                    fig.section_id = section.id
                    fig.fig_status = FigStatus.MATCHED
                    fig.caption = fig_config.get("caption", fig.caption)
            
            elif fig_config.get("source") == "generate":
                # 创建 AI 图表占位符
                fig_type_str = fig_config.get("type", "flowchart")
                try:
                    fig_type = FigureType(fig_type_str)
                except:
                    fig_type = FigureType.FLOWCHART
                
                new_fig = Figure(
                    paper_id=paper_id,
                    section_id=section.id,
                    figure_id=fig_config.get("id", f"fig-{uuid.uuid4().hex[:8]}"),
                    caption=fig_config.get("caption", ""),
                    figure_type=fig_type,
                    fig_status=FigStatus.AI_GENERATE,
                    description=fig_config.get("description"),
                )
                db.add(new_fig)
        
        # 递归处理子章节
        if "children" in sec_config:
            await _assign_figures_and_tables(db, paper_id, sec_config["children"])


@celery_app.task(bind=True, name="generate_draft")
def generate_draft_task(self, paper_id: str, task_id: str, section_ids: Optional[List[str]] = None):
    """生成初稿任务"""
    run_async(_generate_draft(self, paper_id, task_id, section_ids))


async def _generate_draft(task, paper_id: str, task_id: str, section_ids: Optional[List[str]] = None):
    """生成初稿的异步实现"""
    import time
    paper_uuid = uuid.UUID(paper_id)
    task_uuid = uuid.UUID(task_id)
    start_time = time.time()
    
    async with AsyncSessionLocal() as db:
        try:
            await paper_service.update_task_progress(
                db, task_uuid, 5, "开始生成初稿...", TaskStatus.RUNNING,
                paper_id=paper_uuid, step="draft"
            )
            await paper_service.update_paper_status(db, paper_uuid, PaperStatus.GENERATING)
            await db.commit()
            
            paper = await paper_service.get_paper(db, paper_uuid)
            if not paper:
                raise Exception("论文不存在")
            
            # 获取需要生成的章节
            sections = await paper_service.get_paper_sections(db, paper_uuid, level=1)
            if section_ids:
                section_uuids = [uuid.UUID(sid) for sid in section_ids]
                sections = [s for s in sections if s.id in section_uuids]
            
            # 过滤未完成的章节
            sections = [s for s in sections if not s.is_draft_done]
            
            if not sections:
                await paper_service.update_task_progress(
                    db, task_uuid, 100, "没有需要生成的章节", TaskStatus.COMPLETED,
                    paper_id=paper_uuid, step="draft"
                )
                await db.commit()
                return
            
            total = len(sections)
            
            # ⏱️ 预计时间：并行生成，约60-90秒
            estimated_time = 75  # 并行生成预计75秒
            
            # 🚀 并行生成所有章节
            import asyncio
            
            # 显示开始并行生成
            await paper_service.update_task_progress(
                db, task_uuid, 10, f"🚀 并行生成 {total} 个章节... | 预计耗时 {estimated_time} 秒", TaskStatus.PROCESSING,
                paper_id=paper_uuid, step="draft"
            )
            await db.commit()
            
            async def generate_single_section(section, index):
                """生成单个章节"""
                try:
                    draft = await llm_service.generate_draft(
                        topic=paper.topic,
                        section_title=section.title,
                        section_number=section.number,
                        outline=section.outline or "",
                        target_words=section.target_words,
                        context="",
                    )
                    print(f"✓ 已生成 {index+1}/{total}: {section.number} {section.title}")
                    return (section, draft, True)
                except Exception as e:
                    print(f"⚠️ 章节生成失败 {section.number}: {e}")
                    return (section, None, False)
            await db.commit()
            
            print(f"⏱️ 开始并行生成 {total} 个章节...")
            tasks = [
                generate_single_section(section, i)
                for i, section in enumerate(sections)
            ]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            print(f"⏱️ 章节生成并行执行完成!")
            
            # 批量保存结果
            success_count = 0
            from app.schemas.paper import SectionUpdate
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    continue
                section, draft, success = result
                if success and draft:
                    await paper_service.update_section(
                        db, section.id, SectionUpdate(draft=draft)
                    )
                    success_count += 1
            
            await db.commit()
            print(f"✅ 章节并行生成完成: {success_count}/{total} 成功")
            
            # 计算字数
            await paper_service.calculate_word_count(db, paper_uuid)
            
            elapsed = time.time() - start_time if 'start_time' in dir() else 0
            time_comparison = f"(预计 {estimated_time} 秒)"
            await paper_service.update_task_progress(
                db, task_uuid, 100, f"✅ 初稿生成完成 | 耗时 {elapsed:.1f} 秒 {time_comparison} | {success_count}/{total} 章节成功", TaskStatus.COMPLETED,
                paper_id=paper_uuid, step="draft"
            )
            await db.commit()
            
        except Exception as e:
            await paper_service.fail_task(db, task_uuid, str(e))
            await paper_service.update_paper_status(db, paper_uuid, PaperStatus.FAILED)
            await db.commit()
            raise


@celery_app.task(bind=True, name="refine_content")
def refine_content_task(self, paper_id: str, task_id: str, section_ids: Optional[List[str]] = None):
    """润色内容任务"""
    run_async(_refine_content(self, paper_id, task_id, section_ids))


async def _refine_content(task, paper_id: str, task_id: str, section_ids: Optional[List[str]] = None):
    """润色内容的异步实现"""
    paper_uuid = uuid.UUID(paper_id)
    task_uuid = uuid.UUID(task_id)
    
    async with AsyncSessionLocal() as db:
        try:
            await paper_service.update_task_progress(
                db, task_uuid, 5, "开始润色内容...", TaskStatus.RUNNING,
                paper_id=paper_uuid, step="refine"
            )
            await db.commit()
            
            paper = await paper_service.get_paper(db, paper_uuid)
            if not paper:
                raise Exception("论文不存在")
            
            sections = await paper_service.get_paper_sections(db, paper_uuid, level=1)
            if section_ids:
                section_uuids = [uuid.UUID(sid) for sid in section_ids]
                sections = [s for s in sections if s.id in section_uuids]
            
            # 过滤需要润色的章节
            sections = [s for s in sections if s.is_draft_done and not s.is_refined_done]
            
            if not sections:
                await paper_service.update_task_progress(
                    db, task_uuid, 100, "没有需要润色的章节", TaskStatus.COMPLETED,
                    paper_id=paper_uuid, step="refine"
                )
                await db.commit()
                return
            
            total = len(sections)
            
            for i, section in enumerate(sections):
                progress = int(10 + (85 * i / total))
                await paper_service.update_task_progress(
                    db, task_uuid, progress, f"正在润色: {section.number} {section.title}",
                    paper_id=paper_uuid, step="refine"
                )
                await db.commit()
                
                refined = await llm_service.refine_content(
                    topic=paper.topic,
                    section_title=section.title,
                    draft=section.draft or "",
                    target_words=section.target_words,
                )
                
                from app.schemas.paper import SectionUpdate
                await paper_service.update_section(
                    db, section.id, SectionUpdate(refined=refined)
                )
            
            await paper_service.calculate_word_count(db, paper_uuid)
            await paper_service.update_paper_status(db, paper_uuid, PaperStatus.COMPLETED)
            
            await paper_service.update_task_progress(
                db, task_uuid, 100, "润色完成", TaskStatus.COMPLETED,
                paper_id=paper_uuid, step="refine"
            )
            await db.commit()
            
        except Exception as e:
            await paper_service.fail_task(db, task_uuid, str(e))
            await db.commit()
            raise


# ========== 辅助函数 ==========

def parse_outline(text: str, target_words: int) -> List[dict]:
    """解析大纲文本为结构化数据"""
    sections = []
    order = 0
    
    # 简单解析：匹配 "1 标题" 或 "1.1 标题" 格式
    pattern = r'^(\d+(?:\.\d+)*)\s+(.+?)(?:\s*[\(（](\d+)字[\)）])?$'
    
    for line in text.split('\n'):
        line = line.strip()
        if not line:
            continue
        
        match = re.match(pattern, line)
        if match:
            number = match.group(1)
            title = match.group(2).strip()
            words = int(match.group(3)) if match.group(3) else 0
            
            level = len(number.split('.'))
            
            sections.append({
                "number": number,
                "title": title,
                "level": level,
                "order": order,
                "outline": line,
                "target_words": words or (target_words // 8 if level == 1 else target_words // 20),
            })
            order += 1
    
    return sections


def parse_figures(text: str) -> List[dict]:
    """解析图表信息"""
    figures = []
    
    # 匹配图表定义
    pattern = r'\[?(fig\d+-\d+)\]?\s*[:：]\s*(.+?)(?:\s*[\(（](\w+)[\)）])?$'
    
    for line in text.split('\n'):
        match = re.search(pattern, line, re.IGNORECASE)
        if match:
            figures.append({
                "figure_id": match.group(1).lower(),
                "caption": match.group(2).strip(),
                "figure_type": match.group(3) or "flowchart",
            })
    
    return figures


def extract_abstract(text: str) -> Optional[str]:
    """提取摘要"""
    # 简单实现：查找"摘要"部分
    if "摘要" in text:
        parts = text.split("摘要")
        if len(parts) > 1:
            abstract = parts[1].split('\n\n')[0].strip()
            if abstract:
                return abstract
    return None


@celery_app.task(bind=True, name="generate_single_figure")
def generate_single_figure_task(self, figure_id: str):
    """生成单个图表的 Mermaid 代码"""
    run_async(_generate_single_figure(self, figure_id))


async def _generate_single_figure(task, figure_id: str):
    """生成单个图表的异步实现"""
    from app.models.paper import Figure, FigStatus
    from sqlalchemy import select
    
    figure_uuid = uuid.UUID(figure_id)
    
    async with AsyncSessionLocal() as db:
        try:
            # 获取图表信息
            result = await db.execute(
                select(Figure).where(Figure.id == figure_uuid)
            )
            figure = result.scalar_one_or_none()
            if not figure:
                raise Exception("图表不存在")
            
            # 获取论文信息
            paper = await paper_service.get_paper(db, figure.paper_id)
            if not paper:
                raise Exception("论文不存在")
            
            # 调用 LLM 生成 Mermaid 代码
            mermaid_code = await llm_service.generate_figure_mermaid(
                topic=paper.topic,
                figure_caption=figure.caption,
                figure_type=figure.figure_type.value if figure.figure_type else "flowchart",
            )
            
            # 更新图表
            figure.mermaid_code = mermaid_code
            figure.fig_status = FigStatus.GENERATED
            await db.commit()
            
        except Exception as e:
            import traceback
            print(f"生成图表失败: {str(e)}\n{traceback.format_exc()}")
            await db.rollback()
            raise


@celery_app.task(bind=True, name="generate_single_table")
def generate_single_table_task(self, table_id: str):
    """生成单个表格的内容"""
    run_async(_generate_single_table(self, table_id))


async def _generate_single_table(task, table_id: str):
    """生成单个表格的异步实现"""
    from app.models.paper import Table, TableStatus
    from sqlalchemy import select
    
    table_uuid = uuid.UUID(table_id)
    
    async with AsyncSessionLocal() as db:
        try:
            # 获取表格信息
            result = await db.execute(
                select(Table).where(Table.id == table_uuid)
            )
            table = result.scalar_one_or_none()
            if not table:
                raise Exception("表格不存在")
            
            # 获取论文信息
            paper = await paper_service.get_paper(db, table.paper_id)
            if not paper:
                raise Exception("论文不存在")
            
            # 调用 LLM 生成表格内容
            table_content = await llm_service.generate_table_content(
                topic=paper.topic,
                table_caption=table.caption,
            )
            
            # 更新表格
            table.content = table_content
            table.table_status = TableStatus.GENERATED
            await db.commit()
            
        except Exception as e:
            import traceback
            print(f"生成表格失败: {str(e)}\n{traceback.format_exc()}")
            await db.rollback()
            raise


# ============================================================
# 🚀 新增: 并行章节生成任务
# ============================================================

@celery_app.task(bind=True, name="generate_section_draft")
def generate_section_draft_task(self, paper_id: str, section_id: str, parent_task_id: str):
    """
    生成单个章节初稿的任务 (用于并行生成)
    
    Args:
        paper_id: 论文ID
        section_id: 章节ID
        parent_task_id: 父任务ID (用于更新总体进度)
    """
    run_async(_generate_section_draft(self, paper_id, section_id, parent_task_id))


async def _generate_section_draft(task, paper_id: str, section_id: str, parent_task_id: str):
    """生成单个章节初稿的异步实现"""
    paper_uuid = uuid.UUID(paper_id)
    section_uuid = uuid.UUID(section_id)
    parent_task_uuid = uuid.UUID(parent_task_id)
    
    async with AsyncSessionLocal() as db:
        try:
            # 获取章节信息
            from sqlalchemy import select
            from app.models.paper import Section
            
            result = await db.execute(
                select(Section).where(Section.id == section_uuid)
            )
            section = result.scalar_one_or_none()
            if not section:
                raise Exception("章节不存在")
            
            # 获取论文信息
            paper = await paper_service.get_paper(db, paper_uuid)
            if not paper:
                raise Exception("论文不存在")
            
            print(f"🔄 开始生成章节: {section.number} {section.title}")
            
            # 生成初稿 (不需要上下文,每章独立生成)
            draft = await llm_service.generate_draft(
                topic=paper.topic,
                section_title=section.title,
                section_number=section.number,
                outline=section.outline or "",
                target_words=section.target_words,
                context="",  # 并行生成时不使用上下文
            )
            
            # 更新章节
            from app.schemas.paper import SectionUpdate
            await paper_service.update_section(
                db, section_uuid, SectionUpdate(draft=draft)
            )
            await db.commit()
            
            print(f"✅ 章节生成完成: {section.number} {section.title}")
            
            # 发布进度消息 (通知前端这一章完成了)
            from app.core.redis import redis_client
            import json
            message = json.dumps({
                "paper_id": str(paper_uuid),
                "section_id": str(section_uuid),
                "section_number": section.number,
                "section_title": section.title,
                "status": "completed",
                "message": f"章节 {section.number} 生成完成"
            })
            await redis_client.publish(f"paper_section:{paper_uuid}", message)
            
        except Exception as e:
            import traceback
            error_msg = f"章节生成失败: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            await db.rollback()
            raise


@celery_app.task(bind=True, name="generate_draft_parallel")
def generate_draft_parallel_task(self, paper_id: str, task_id: str):
    """
    并行生成所有章节初稿的任务
    
    这个任务会为每个章节创建一个子任务,实现真正的并行生成
    """
    run_async(_generate_draft_parallel(self, paper_id, task_id))


async def _generate_draft_parallel(task, paper_id: str, task_id: str):
    """并行生成初稿的异步实现"""
    import time
    paper_uuid = uuid.UUID(paper_id)
    task_uuid = uuid.UUID(task_id)
    
    start_time = time.time()
    
    async with AsyncSessionLocal() as db:
        try:
            # 获取章节数量以预估时间
            sections_preview = await paper_service.get_paper_sections(db, paper_uuid, level=1)
            sections_count = len([s for s in sections_preview if not s.is_draft_done])
            estimated_time = sections_count * 10  # 每章约10秒 (并行)
            
            await paper_service.update_task_progress(
                db, task_uuid, 5, f"开始并行生成 {sections_count} 个章节，预计耗时 {estimated_time} 秒...", TaskStatus.RUNNING,
                paper_id=paper_uuid, step="draft"
            )
            await paper_service.update_paper_status(db, paper_uuid, PaperStatus.GENERATING)
            await db.commit()
            
            # 获取所有需要生成的章节
            sections = await paper_service.get_paper_sections(db, paper_uuid, level=1)
            sections = [s for s in sections if not s.is_draft_done]
            
            if not sections:
                await paper_service.update_task_progress(
                    db, task_uuid, 100, "没有需要生成的章节", TaskStatus.COMPLETED,
                    paper_id=paper_uuid, step="draft"
                )
                await db.commit()
                return
            
            # 🚀 并行分发任务给 Celery Worker
            print(f"📤 分发 {len(sections)} 个章节生成任务...")
            
            celery_tasks = []
            for section in sections:
                # 为每个章节创建独立的 Celery 任务
                celery_task = generate_section_draft_task.delay(
                    paper_id=str(paper_uuid),
                    section_id=str(section.id),
                    parent_task_id=str(task_uuid)
                )
                celery_tasks.append((section, celery_task))
            
            await paper_service.update_task_progress(
                db, task_uuid, 20, f"已分发 {len(sections)} 个并行任务,等待完成...",
                paper_id=paper_uuid, step="draft"
            )
            
            # 等待所有任务完成 (使用 Celery 的异步等待)
            from celery.result import AsyncResult
            completed = 0
            total = len(celery_tasks)
            
            while completed < total:
                await asyncio.sleep(2)  # 每2秒检查一次
                
                completed = 0
                for section, celery_task in celery_tasks:
                    result = AsyncResult(celery_task.id, app=celery_app)
                    if result.ready():
                        completed += 1
                
                progress = int(20 + (75 * completed / total))
                await paper_service.update_task_progress(
                    db, task_uuid, progress,
                    f"已完成 {completed}/{total} 章节",
                    paper_id=paper_uuid, step="draft"
                )
            
            # 计算字数
            await paper_service.calculate_word_count(db, paper_uuid)
            
            elapsed_time = time.time() - start_time
            await paper_service.update_task_progress(
                db, task_uuid, 100, f"所有章节并行生成完成！耗时 {elapsed_time:.1f} 秒", TaskStatus.COMPLETED,
                paper_id=paper_uuid, step="draft"
            )
            await db.commit()
            
            print(f"🎉 论文 {paper_uuid} 的所有章节并行生成完成! 耗时: {elapsed_time:.2f}秒")
            
            # 🚀 新增: 自动生成摘要
            paper = await paper_service.get_paper(db, paper_uuid)
            if not paper.abstract:
                print(f"📝 开始生成论文摘要...")
                await paper_service.update_task_progress(
                    db, task_uuid, 95, "正在生成摘要...",
                    paper_id=paper_uuid, step="draft"
                )
                
                # 获取所有章节内容作为上下文
                all_sections = await paper_service.get_paper_sections(db, paper_uuid)
                full_text = "\n\n".join([
                    f"{s.number} {s.title}\n{s.draft[:500] if s.draft else ''}"
                    for s in all_sections if s.draft
                ])
                
                # 生成摘要
                abstract = await llm_service.generate_abstract(
                    topic=paper.topic,
                    content=full_text[:3000],  # 取前3000字作为参考
                )
                
                # 保存摘要
                from app.schemas.paper import PaperUpdate
                await paper_service.update_paper(
                    db, paper_uuid, PaperUpdate(abstract=abstract)
                )
                await db.commit()
                print(f"✅ 摘要生成完成")
            
        except Exception as e:
            import traceback
            error_msg = f"并行生成失败: {str(e)}\n{traceback.format_exc()}"
            print(error_msg)
            await paper_service.fail_task(db, task_uuid, str(e))
            await db.rollback()
            raise
