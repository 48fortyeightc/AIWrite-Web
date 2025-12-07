# AIWrite Web

基于 FastAPI + Vue 3 的 AI 论文写作助手 Web 版本。

## 技术栈

### 后端
- **FastAPI** - 高性能异步 API 框架
- **SQLite** - 轻量级数据库
- **Celery** - 异步任务队列
- **SQLAlchemy 2.0** - 异步 ORM

### 前端
- **Vue 3** - 渐进式前端框架
- **Vite** - 现代化构建工具
- **Element Plus** - UI 组件库
- **Pinia** - 状态管理
- **TypeScript** - 类型安全
- **Axios** - HTTP 客户端

## 快速开始

### 启动项目

**1. 启动后端:**
```powershell
cd web\backend
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

**2. 启动前端:**
```powershell
cd web\frontend
npm run dev
```

**3. 启动 Celery:**
```powershell
cd web\backend
celery -A app.core.celery_app worker --loglevel=info --pool=solo
```

### 访问

- 前端：`npm run dev` 显示的地址（通常是 http://localhost:5173）
- API 文档：http://localhost:8000/docs

## API 接口

### 论文管理

| 方法 | 路径 | 描述 |
|------|------|------|
| POST | /api/papers | 创建论文 |
| GET | /api/papers | 获取论文列表 |
| GET | /api/papers/{id} | 获取论文详情 |
| PATCH | /api/papers/{id} | 更新论文 |
| DELETE | /api/papers/{id} | 删除论文 |
| POST | /api/papers/{id}/generate | 触发生成任务 |
| POST | /api/papers/{id}/export | 导出论文 |

### 任务管理

| 方法 | 路径 | 描述 |
|------|------|------|
| GET | /api/tasks/{id} | 获取任务状态 |
| POST | /api/tasks/{id}/cancel | 取消任务 |

### WebSocket

- `/ws/papers/{paper_id}` - 实时进度推送

## 项目结构

```
web/
├── backend/
│   ├── app/
│   │   ├── api/          # API 路由
│   │   ├── core/         # 核心配置
│   │   ├── models/       # 数据库模型
│   │   ├── schemas/      # Pydantic 模型
│   │   ├── services/     # 业务逻辑
│   │   └── tasks/        # Celery 任务
│   ├── alembic/          # 数据库迁移
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api/          # API 调用
│   │   ├── components/   # 组件
│   │   ├── router/       # 路由
│   │   ├── stores/       # 状态管理
│   │   ├── types/        # TypeScript 类型
│   │   └── views/        # 页面
│   └── package.json
├── docker-compose.yml
├── Dockerfile.backend
├── Dockerfile.celery
├── Dockerfile.frontend
└── nginx.conf
```

## 配置说明

项目配置文件位于 `web/backend/.env`，需配置 LLM API Key 等信息。

## License

MIT
