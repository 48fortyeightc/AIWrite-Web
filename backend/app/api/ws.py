"""WebSocket 路由"""
import asyncio
import uuid
import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_db, AsyncSessionLocal
from app.core.redis import get_redis, subscribe_progress
from app.services.paper_service import paper_service

router = APIRouter(prefix="/ws", tags=["websocket"])


class ConnectionManager:
    """WebSocket 连接管理器"""
    
    def __init__(self):
        self.active_connections: dict[str, list[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, paper_id: str):
        """接受连接"""
        await websocket.accept()
        if paper_id not in self.active_connections:
            self.active_connections[paper_id] = []
        self.active_connections[paper_id].append(websocket)
    
    def disconnect(self, websocket: WebSocket, paper_id: str):
        """断开连接"""
        if paper_id in self.active_connections:
            if websocket in self.active_connections[paper_id]:
                self.active_connections[paper_id].remove(websocket)
            if not self.active_connections[paper_id]:
                del self.active_connections[paper_id]
    
    async def send_message(self, paper_id: str, message: dict):
        """发送消息给指定论文的所有连接"""
        if paper_id in self.active_connections:
            for connection in self.active_connections[paper_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    pass
    
    async def broadcast(self, message: dict):
        """广播消息"""
        for connections in self.active_connections.values():
            for connection in connections:
                try:
                    await connection.send_json(message)
                except Exception:
                    pass


manager = ConnectionManager()


@router.websocket("/papers/{paper_id}")
async def paper_websocket(
    websocket: WebSocket,
    paper_id: str,
):
    """论文进度 WebSocket"""
    await manager.connect(websocket, paper_id)
    
    # 启动 Redis 订阅任务
    redis_task = asyncio.create_task(
        listen_redis_progress(websocket, paper_id)
    )
    
    try:
        # 持续监听客户端消息
        while True:
            try:
                # 接收客户端消息（心跳或请求）
                data = await asyncio.wait_for(
                    websocket.receive_text(),
                    timeout=30
                )
                
                message = json.loads(data)
                
                if message.get("type") == "ping":
                    await websocket.send_json({"type": "pong"})
                
                elif message.get("type") == "get_progress":
                    # 查询任务进度
                    task_id = message.get("task_id")
                    if task_id:
                        async with AsyncSessionLocal() as db:
                            task = await paper_service.get_task(db, uuid.UUID(task_id))
                            if task:
                                await websocket.send_json({
                                    "type": "progress",
                                    "task_id": task_id,
                                    "data": {
                                        "progress": task.progress,
                                        "message": task.message,
                                        "status": task.status.value,
                                    }
                                })
                        
            except asyncio.TimeoutError:
                # 发送心跳
                try:
                    await websocket.send_json({"type": "ping"})
                except Exception:
                    break
                
    except WebSocketDisconnect:
        pass
    finally:
        redis_task.cancel()
        manager.disconnect(websocket, paper_id)


async def listen_redis_progress(websocket: WebSocket, paper_id: str):
    """监听 Redis 进度频道并推送给 WebSocket 客户端"""
    try:
        print(f"[WS Subscribe] Subscribing to paper: {paper_id}")
        pubsub, client = await subscribe_progress(paper_id)
        print(f"[WS Subscribe] Successfully subscribed to paper_progress:{paper_id}")
        
        try:
            async for message in pubsub.listen():
                print(f"[WS Subscribe] Received Redis message: {message}")
                if message["type"] == "message":
                    data = json.loads(message["data"])
                    print(f"[WS Subscribe] Sending to client: {data}")
                    try:
                        await websocket.send_json(data)
                    except Exception as e:
                        print(f"[WS Subscribe] Error sending to client: {e}")
                        break
        finally:
            await pubsub.unsubscribe()
            await client.close()
    except asyncio.CancelledError:
        print(f"[WS Subscribe] Task cancelled for paper: {paper_id}")
        pass
    except Exception as e:
        # Redis 不可用时静默处理
        print(f"[WS Subscribe] Error: {e}")
        pass


# 导入数据库会话
from app.core.database import AsyncSessionLocal


async def push_progress(paper_id: str, task_id: str, progress: int, message: str):
    """推送进度更新"""
    await manager.send_message(paper_id, {
        "type": "progress",
        "task_id": task_id,
        "data": {
            "progress": progress,
            "message": message,
        }
    })


@router.websocket("/papers/{paper_id}/stream/{section_id}")
async def section_stream(
    websocket: WebSocket,
    paper_id: str,
    section_id: str,
):
    """
    🚀 流式生成章节内容的 WebSocket 端点
    
    客户端连接后,服务端会边生成边推送章节内容
    """
    await websocket.accept()
    
    try:
        async with AsyncSessionLocal() as db:
            # 获取论文和章节信息
            paper = await paper_service.get_paper(db, uuid.UUID(paper_id))
            if not paper:
                await websocket.send_json({"type": "error", "message": "论文不存在"})
                await websocket.close()
                return
            
            from sqlalchemy import select
            from app.models.paper import Section
            result = await db.execute(select(Section).where(Section.id == uuid.UUID(section_id)))
            section = result.scalar_one_or_none()
            
            if not section:
                await websocket.send_json({"type": "error", "message": "章节不存在"})
                await websocket.close()
                return
            
            # 发送开始消息
            await websocket.send_json({
                "type": "start",
                "section_id": section_id,
                "section_title": section.title,
                "message": "开始生成章节内容..."
            })
            
            # 流式生成内容
            from app.services.llm_service import llm_service
            full_content = ""
            
            async for chunk in llm_service.generate_draft_stream(
                topic=paper.topic,
                section_title=section.title,
                section_number=section.number,
                outline=section.outline or "",
                target_words=section.target_words,
                context="",
            ):
                full_content += chunk
                # 推送增量内容
                await websocket.send_json({
                    "type": "chunk",
                    "section_id": section_id,
                    "content": chunk,
                    "full_content": full_content,
                })
            
            # 保存完整内容到数据库
            from app.schemas.paper import SectionUpdate
            await paper_service.update_section(
                db, uuid.UUID(section_id), SectionUpdate(draft=full_content)
            )
            await db.commit()
            
            # 发送完成消息
            await websocket.send_json({
                "type": "complete",
                "section_id": section_id,
                "message": "章节生成完成",
                "total_length": len(full_content),
            })
            
    except WebSocketDisconnect:
        print(f"客户端断开连接: paper={paper_id}, section={section_id}")
    except Exception as e:
        print(f"流式生成错误: {e}")
        import traceback
        traceback.print_exc()
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except:
            pass
    finally:
        try:
            await websocket.close()
        except:
            pass
