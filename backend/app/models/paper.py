"""论文相关数据库模型"""
import uuid
from datetime import datetime
from enum import Enum
from typing import Optional, List
from sqlalchemy import (
    String, Text, Integer, Float, Boolean, DateTime, 
    ForeignKey, Enum as SQLEnum, JSON
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base


class PaperStatus(str, Enum):
    """论文状态"""
    DRAFT = "draft"           # 草稿
    GENERATING = "generating" # 生成中
    COMPLETED = "completed"   # 已完成
    FAILED = "failed"         # 失败


class TaskStatus(str, Enum):
    """任务状态"""
    PENDING = "pending"       # 等待中
    RUNNING = "running"       # 运行中
    COMPLETED = "completed"   # 已完成
    FAILED = "failed"         # 失败


class FigureType(str, Enum):
    """图表类型"""
    FLOWCHART = "flowchart"
    SEQUENCE = "sequence"
    CLASS = "class"
    ER = "er"
    GANTT = "gantt"
    PIE = "pie"
    MINDMAP = "mindmap"
    OTHER = "other"


class FigStatus(str, Enum):
    """图片状态"""
    UPLOADED = "uploaded"        # 用户刚上传，未识别
    MATCHED = "matched"          # 已识别并分配到章节
    AI_GENERATE = "ai_generate"  # 待 AI 生成
    GENERATED = "generated"      # AI 已生成


class TableStatus(str, Enum):
    """表格状态"""
    PENDING = "pending"      # 待生成
    GENERATED = "generated"  # AI 已生成
    MANUAL = "manual"        # 用户手动创建


class Paper(Base):
    """论文模型"""
    __tablename__ = "papers"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    topic: Mapped[str] = mapped_column(Text, nullable=False)
    keywords: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    abstract: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    status: Mapped[PaperStatus] = mapped_column(
        SQLEnum(PaperStatus), default=PaperStatus.DRAFT
    )
    word_count: Mapped[int] = mapped_column(Integer, default=0)
    target_word_count: Mapped[int] = mapped_column(Integer, default=8000)
    
    # 配置
    config: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    
    # 关系
    sections: Mapped[List["Section"]] = relationship(
        "Section", back_populates="paper", cascade="all, delete-orphan",
        order_by="Section.order"
    )
    figures: Mapped[List["Figure"]] = relationship(
        "Figure", back_populates="paper", cascade="all, delete-orphan"
    )
    tables: Mapped[List["Table"]] = relationship(
        "Table", back_populates="paper", cascade="all, delete-orphan"
    )
    tasks: Mapped[List["Task"]] = relationship(
        "Task", back_populates="paper", cascade="all, delete-orphan"
    )


class Section(Base):
    """章节模型"""
    __tablename__ = "sections"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("papers.id", ondelete="CASCADE")
    )
    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sections.id", ondelete="CASCADE"),
        nullable=True
    )
    
    number: Mapped[str] = mapped_column(String(20), nullable=False)  # 如 "1", "1.1", "1.1.1"
    title: Mapped[str] = mapped_column(String(500), nullable=False)
    level: Mapped[int] = mapped_column(Integer, nullable=False)  # 1=章, 2=节, 3=小节
    order: Mapped[int] = mapped_column(Integer, nullable=False)  # 排序
    
    # 内容
    outline: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    draft: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    refined: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    final: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 字数统计
    target_words: Mapped[int] = mapped_column(Integer, default=0)
    actual_words: Mapped[int] = mapped_column(Integer, default=0)
    
    # 状态
    is_draft_done: Mapped[bool] = mapped_column(Boolean, default=False)
    is_refined_done: Mapped[bool] = mapped_column(Boolean, default=False)
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    
    # 关系
    paper: Mapped["Paper"] = relationship("Paper", back_populates="sections")
    parent: Mapped[Optional["Section"]] = relationship(
        "Section", remote_side=[id], back_populates="children"
    )
    children: Mapped[List["Section"]] = relationship(
        "Section", back_populates="parent", cascade="all, delete-orphan"
    )
    figures: Mapped[List["Figure"]] = relationship(
        "Figure", back_populates="section"
    )
    tables: Mapped[List["Table"]] = relationship(
        "Table", back_populates="section"
    )


class Figure(Base):
    """图表模型"""
    __tablename__ = "figures"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("papers.id", ondelete="CASCADE")
    )
    section_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sections.id", ondelete="SET NULL"),
        nullable=True
    )
    
    figure_id: Mapped[str] = mapped_column(String(50), nullable=False)  # 如 "fig3-1" 或 "img-1"
    caption: Mapped[str] = mapped_column(String(500), nullable=False)
    
    # 图片类型和状态
    figure_type: Mapped[Optional[FigureType]] = mapped_column(
        SQLEnum(FigureType), nullable=True
    )
    fig_status: Mapped[FigStatus] = mapped_column(
        SQLEnum(FigStatus), default=FigStatus.UPLOADED
    )
    
    # 用户上传的图片
    image_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # Vision API 识别结果
    
    # AI 生成的 Mermaid 图表
    mermaid_code: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 位置提示
    position: Mapped[str] = mapped_column(String(20), default="here")  # here, top, bottom
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    
    # 关系
    paper: Mapped["Paper"] = relationship("Paper", back_populates="figures")
    section: Mapped[Optional["Section"]] = relationship(
        "Section", back_populates="figures"
    )


class Table(Base):
    """表格模型"""
    __tablename__ = "tables"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("papers.id", ondelete="CASCADE")
    )
    section_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), ForeignKey("sections.id", ondelete="SET NULL"),
        nullable=True
    )
    
    table_id: Mapped[str] = mapped_column(String(50), nullable=False)  # "tab-3-1"
    caption: Mapped[str] = mapped_column(String(500), nullable=False)
    
    status: Mapped[TableStatus] = mapped_column(
        SQLEnum(TableStatus), default=TableStatus.PENDING
    )
    content: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # Markdown 格式
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    excel_path: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)  # 如果从 Excel 导入
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow, onupdate=datetime.utcnow
    )
    
    # 关系
    paper: Mapped["Paper"] = relationship("Paper", back_populates="tables")
    section: Mapped[Optional["Section"]] = relationship(
        "Section", back_populates="tables"
    )


class Task(Base):
    """异步任务模型"""
    __tablename__ = "tasks"
    
    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    paper_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("papers.id", ondelete="CASCADE")
    )
    
    celery_task_id: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True, index=True
    )
    task_type: Mapped[str] = mapped_column(String(50), nullable=False)  # outline, draft, refine, export
    status: Mapped[TaskStatus] = mapped_column(
        SQLEnum(TaskStatus), default=TaskStatus.PENDING
    )
    
    # 进度 0-100
    progress: Mapped[int] = mapped_column(Integer, default=0)
    message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # 结果
    result: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
    
    # 时间戳
    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.utcnow
    )
    started_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime, nullable=True
    )
    
    # 关系
    paper: Mapped["Paper"] = relationship("Paper", back_populates="tasks")
