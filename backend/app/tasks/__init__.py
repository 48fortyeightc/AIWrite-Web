"""Celery 任务"""
from .paper_tasks import generate_outline_task, generate_draft_task, refine_content_task

__all__ = ["generate_outline_task", "generate_draft_task", "refine_content_task"]
