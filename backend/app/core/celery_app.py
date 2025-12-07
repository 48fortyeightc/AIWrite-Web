"""Celery 应用配置"""
from celery import Celery
from .config import settings


celery_app = Celery(
    "aiwrite",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND,
    include=["app.tasks.paper_tasks"],
)

# Celery 配置
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=3600,  # 任务超时1小时
    worker_prefetch_multiplier=1,  # 一次只取一个任务
    result_expires=86400,  # 结果保留24小时
)
