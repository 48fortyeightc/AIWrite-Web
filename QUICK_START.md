# AIWrite Web 快速启动指南

## 📋 前置条件

确保以下服务正在运行:
- **PostgreSQL 18** (端口 5432, 用户名: `postgres`, 密码: `123123`, 数据库: `aiwrite`)
- **Redis** (端口 6379)

## 🚀 方式一: 使用启动脚本(推荐)

**在 `web` 目录下,依次打开 3 个 PowerShell 终端:**

### 终端 1: 启动后端 API
```powershell
.\start-backend.ps1
```
等待显示 `INFO: Application startup complete.`

### 终端 2: 启动 Celery Worker
```powershell
.\start-celery.ps1
```
等待显示 `celery@xxx ready.`

### 终端 3: 启动前端
```powershell
.\start-frontend.ps1
```
等待显示 `Local: http://localhost:5173/`

---

## 🚀 方式二: 手动启动

### 1. 后端启动

```powershell
# 进入后端目录
cd web\backend

# 创建虚拟环境(首次)
python -m venv venv

# 激活虚拟环境
.\venv\Scripts\activate

# 安装依赖(首次)
pip install -r requirements.txt

# 配置环境变量
# 复制 .env.example 为 .env 并填写配置

# 运行数据库迁移(首次)
python manual_migration.py

# 启动后端服务
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000

# 新开一个终端,启动 Celery Worker
cd web\backend
.\venv\Scripts\activate
celery -A app.core.celery_app worker --loglevel=info --pool=solo
```

**后端服务**: http://localhost:8000
**API 文档**: http://localhost:8000/docs

### 2. 前端启动

```powershell
# 进入前端目录
cd web\frontend

# 安装依赖(首次)
npm install

# 启动开发服务器
npm run dev
```

**前端服务**: http://localhost:5173

## 📋 前置条件

### 必需服务

1. **PostgreSQL 18**
   ```powershell
   # 检查是否安装
   psql --version
   
   # 启动服务
   # Windows: 服务管理器中启动 postgresql-x64-18
   
   # 创建数据库
   psql -U postgres
   CREATE DATABASE aiwrite;
   \q
   ```

2. **Redis 7**
   ```powershell
   # 检查是否安装
   redis-cli --version
   
   # 启动服务
   redis-server
   
   # 或者使用 Docker
   docker run -d -p 6379:6379 redis:7-alpine
   ```

### 可选服务

3. **Docker Desktop**(用于容器化部署)
   ```powershell
   docker --version
   docker-compose --version
   ```

## 🔧 环境配置

### 后端环境变量(.env)

在 `web/backend/.env` 创建文件:

```env
# 数据库配置
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/aiwrite

# Redis 配置
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2

# LLM API 配置
LLM_API_KEY=your_api_key_here
LLM_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
LLM_MODEL=your_model_name

# Vision API 配置(Azure OpenAI)
VISION_API_KEY=your_vision_api_key
VISION_ENDPOINT=https://your-resource.openai.azure.com/
VISION_API_VERSION=2024-02-15-preview
VISION_DEPLOYMENT_NAME=your_deployment_name

# 文件上传配置
UPLOAD_DIR=./uploads
MAX_UPLOAD_SIZE=10485760

# CORS 配置
CORS_ORIGINS=["http://localhost:5173","http://localhost:3000"]
```

### 前端环境变量(.env)

在 `web/frontend/.env.development` 创建文件:

```env
VITE_API_BASE_URL=http://localhost:8000/api
VITE_WS_BASE_URL=ws://localhost:8000/api
```

## 🧪 测试功能

### 1. 测试后端 API

```powershell
# 测试健康检查
curl http://localhost:8000/api/health

# 测试创建论文(需要先运行服务)
cd web\backend
python test_complete_workflow.py
```

### 2. 测试前端页面

1. 打开浏览器访问 http://localhost:5173
2. 点击"新建论文"
3. 填写表单并上传文件
4. 查看生成进度

## 📦 Docker 快速启动

如果已安装 Docker Desktop:

```powershell
cd web

# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f backend

# 停止服务
docker-compose down
```

服务地址:
- 前端: http://localhost:80
- 后端 API: http://localhost:8000
- API 文档: http://localhost:8000/docs

## 🔍 常见问题

### 1. 后端启动失败

**问题**: `ModuleNotFoundError: No module named 'xxx'`
**解决**: 确保已激活虚拟环境并安装依赖
```powershell
.\venv\Scripts\activate
pip install -r requirements.txt
```

### 2. 数据库连接失败

**问题**: `could not connect to server`
**解决**: 
- 检查 PostgreSQL 服务是否启动
- 检查 `.env` 中的 `DATABASE_URL` 是否正确
- 确保数据库 `aiwrite` 已创建

### 3. Celery Worker 无法启动

**问题**: `ImportError` 或连接错误
**解决**:
- 确保 Redis 服务已启动:`redis-cli ping`
- Windows 下需要使用 `--pool=solo` 参数
- 检查 `.env` 中的 Redis 配置

### 4. 前端编译错误

**问题**: `Module not found: mermaid`
**解决**:
```powershell
cd web\frontend
npm install
```

### 5. 文件上传失败

**问题**: `413 Request Entity Too Large`
**解决**: 检查 Nginx 配置和后端 `MAX_UPLOAD_SIZE` 设置

### 6. WebSocket 连接失败

**问题**: WebSocket 无法连接
**解决**:
- 检查后端服务是否运行
- 检查防火墙设置
- 确保 CORS 配置正确

## 📚 开发指南

### 后端开发

```powershell
# 创建数据库迁移
cd web\backend
alembic revision --autogenerate -m "description"

# 应用迁移
alembic upgrade head

# 运行测试
pytest tests/

# 代码格式化
black app/
isort app/
```

### 前端开发

```powershell
# 安装新依赖
npm install package-name

# 类型检查
npm run type-check

# 代码格式化
npm run lint

# 构建生产版本
npm run build

# 预览构建结果
npm run preview
```

## 🎯 下一步

1. ✅ 确认所有服务正常运行
2. ✅ 创建测试论文并上传文件
3. ✅ 查看生成进度和结果
4. ✅ 测试图表管理功能
5. ✅ 导出论文为 Word 文档

## 📞 获取帮助

- 查看完整文档: `web/COMPLETE_IMPLEMENTATION.md`
- 查看后端文档: `web/backend/IMPLEMENTATION_SUMMARY.md`
- 查看前端文档: `web/frontend/README.md`
- 查看部署文档: `web/DEPLOYMENT_CHECKLIST.md`

---

**祝您使用愉快!** 🚀
