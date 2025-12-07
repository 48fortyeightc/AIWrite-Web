"""Redis 客户端配置"""
import json
import redis.asyncio as redis
from typing import Optional
from .config import settings

# 创建异步 Redis 连接池
redis_pool = redis.ConnectionPool.from_url(
    settings.REDIS_URL,
    decode_responses=True,
    max_connections=20,
)


async def get_redis() -> redis.Redis:
    """获取 Redis 客户端"""
    return redis.Redis(connection_pool=redis_pool)


async def close_redis():
    """关闭 Redis 连接池"""
    await redis_pool.disconnect()


# ========== 进度推送相关 ==========

PROGRESS_CHANNEL_PREFIX = "paper_progress:"


async def publish_progress(
    paper_id: str, 
    task_id: str, 
    progress: int, 
    message: str,
    status: str = "running",
    step: Optional[str] = None,
):
    """发布进度更新到 Redis 频道"""
    client = await get_redis()
    channel = f"{PROGRESS_CHANNEL_PREFIX}{paper_id}"
    data = json.dumps({
        "type": "progress",
        "paper_id": paper_id,
        "task_id": task_id,
        "progress": progress,
        "message": message,
        "status": status,
        "step": step,
    })
    print(f"[Redis Publish] Channel: {channel}, Progress: {progress}, Message: {message}")
    result = await client.publish(channel, data)
    print(f"[Redis Publish] Subscribers count: {result}")
    await client.close()


async def subscribe_progress(paper_id: str):
    """订阅论文进度频道"""
    client = redis.Redis.from_url(settings.REDIS_URL, decode_responses=True)
    pubsub = client.pubsub()
    channel = f"{PROGRESS_CHANNEL_PREFIX}{paper_id}"
    await pubsub.subscribe(channel)
    return pubsub, client
