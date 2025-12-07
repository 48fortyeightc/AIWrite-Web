"""论文相关 Pydantic Schemas"""
from datetime import datetime
from typing import Optional, List
from uuid import UUID
from pydantic import BaseModel, Field
from app.models.paper import PaperStatus, TaskStatus, FigureType


# ========== Paper Schemas ==========

class PaperCreate(BaseModel):
    """创建论文请求"""
    title: str = Field(..., min_length=1, max_length=500)
    topic: str = Field(..., min_length=10)
    keywords: Optional[str] = None
    target_word_count: int = Field(default=8000, ge=1000, le=50000)
    config: Optional[dict] = None


class PaperUpdate(BaseModel):
    """更新论文请求"""
    title: Optional[str] = Field(None, min_length=1, max_length=500)
    topic: Optional[str] = None
    keywords: Optional[str] = None
    abstract: Optional[str] = None
    target_word_count: Optional[int] = Field(None, ge=1000, le=50000)
    config: Optional[dict] = None


class SectionResponse(BaseModel):
    """章节响应"""
    id: UUID
    paper_id: UUID
    parent_id: Optional[UUID] = None
    number: str
    title: str
    level: int
    order: int
    outline: Optional[str] = None
    draft: Optional[str] = None
    refined: Optional[str] = None
    final: Optional[str] = None
    target_words: int = 0
    actual_words: int = 0
    is_draft_done: bool = False
    is_refined_done: bool = False
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class FigureResponse(BaseModel):
    """图表响应"""
    id: UUID
    paper_id: UUID
    section_id: Optional[UUID] = None
    figure_id: str
    caption: str
    figure_type: Optional[str] = None
    fig_status: str
    mermaid_code: Optional[str] = None
    image_path: Optional[str] = None
    description: Optional[str] = None
    position: str = "here"
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class TableResponse(BaseModel):
    """表格响应"""
    id: UUID
    paper_id: UUID
    section_id: Optional[UUID] = None
    table_id: str
    caption: str
    status: str
    content: Optional[str] = None
    description: Optional[str] = None
    excel_path: Optional[str] = None
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


class TaskResponse(BaseModel):
    """任务响应"""
    id: UUID
    paper_id: UUID
    celery_task_id: Optional[str] = None
    task_type: str
    status: TaskStatus
    progress: int = 0
    message: Optional[str] = None
    error: Optional[str] = None
    result: Optional[dict] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    
    class Config:
        from_attributes = True


class PaperResponse(BaseModel):
    """论文详情响应"""
    id: UUID
    title: str
    topic: str
    keywords: Optional[str] = None
    abstract: Optional[str] = None
    status: PaperStatus
    word_count: int = 0
    target_word_count: int = 8000
    config: Optional[dict] = None
    created_at: datetime
    updated_at: datetime
    sections: List[SectionResponse] = []
    figures: List[FigureResponse] = []
    tables: List[TableResponse] = []
    
    class Config:
        from_attributes = True


class PaperListResponse(BaseModel):
    """论文列表响应"""
    id: UUID
    title: str
    status: PaperStatus
    word_count: int = 0
    target_word_count: int = 8000
    created_at: datetime
    updated_at: datetime
    
    class Config:
        from_attributes = True


# ========== Request Schemas ==========

class GenerateRequest(BaseModel):
    """生成请求"""
    step: str = Field(..., pattern="^(outline|draft|refine|figures)$")
    section_ids: Optional[List[UUID]] = None  # 指定章节，为空则全部


class ExportRequest(BaseModel):
    """导出请求"""
    format: str = Field(..., pattern="^(word|latex|pdf)$")
    include_figures: bool = True


# ========== Section Update ==========

class SectionUpdate(BaseModel):
    """更新章节内容"""
    outline: Optional[str] = None
    draft: Optional[str] = None
    refined: Optional[str] = None
    final: Optional[str] = None


# ========== WebSocket Messages ==========

class WSMessage(BaseModel):
    """WebSocket 消息"""
    type: str  # progress, completed, error
    task_id: str
    data: dict


class ProgressMessage(BaseModel):
    """进度消息"""
    task_type: str
    progress: int
    message: str
    current_section: Optional[str] = None
