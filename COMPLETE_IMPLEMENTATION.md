# AIWrite Web 版本完整实现总结

## 📋 项目概览

AIWrite Web 版本是一个基于 FastAPI + Vue 3 的全栈论文生成系统,支持图表识别、智能分配和实时生成。

### 核心特性

1. **文件上传创建论文**
   - 支持多图片上传(jpg/png/gif/bmp)
   - 支持 Excel 表格上传(.xlsx/.xls/.csv)
   - Vision API 自动识别图片内容
   - OCR 识别表格数据

2. **实时生成进度**
   - WebSocket 实时推送
   - 4 步骤状态追踪
   - 图片识别结果展示
   - 进度条动态更新

3. **智能图表管理**
   - LLM 智能分配图表到章节
   - 手动调整图表位置
   - 按需生成图片/表格
   - 状态机管理(pending → assigned → generated)

4. **完整的生成流程**
   - Celery 异步任务队列
   - Redis 任务状态管理
   - 多步骤生成(大纲 → 初稿 → 润色)
   - 支持导出 Word/LaTeX

## 🏗️ 技术架构

### 后端技术栈

| 组件 | 技术 | 版本 | 用途 |
|------|------|------|------|
| Web 框架 | FastAPI | 0.109.0 | RESTful API 和 WebSocket |
| 数据库 | PostgreSQL | 18 | 持久化存储 |
| ORM | SQLAlchemy | 2.0 | 数据库操作 |
| 任务队列 | Celery | 5.3 | 异步任务处理 |
| 消息队列 | Redis | 7+ | Celery broker 和结果存储 |
| 数据库迁移 | Alembic | 1.13 | Schema 版本管理 |
| Vision API | Azure/OpenAI | - | 图片识别 |
| LLM | OpenAI/Azure | GPT-4 | 内容生成和图表分配 |

### 前端技术栈

| 组件 | 技术 | 版本 | 用途 |
|------|------|------|------|
| 框架 | Vue | 3.4 | UI 框架 |
| 语言 | TypeScript | 5.3 | 类型安全 |
| UI 组件 | Element Plus | 2.5 | 组件库 |
| 路由 | Vue Router | 4.2 | SPA 路由 |
| 状态管理 | Pinia | 2.1 | 全局状态 |
| HTTP 客户端 | Axios | 1.6 | API 请求 |
| 图表渲染 | Mermaid | 10.6 | 流程图渲染 |
| 构建工具 | Vite | 5.0 | 开发和构建 |

## 📂 项目结构

```
web/
├── backend/                    # FastAPI 后端
│   ├── app/
│   │   ├── api/               # API 路由
│   │   │   ├── papers.py      # 论文 CRUD + 文件上传
│   │   │   ├── figures.py     # 图片管理
│   │   │   ├── tables.py      # 表格管理
│   │   │   ├── tasks.py       # 任务状态查询
│   │   │   └── ws.py          # WebSocket 实时推送
│   │   ├── core/              # 核心配置
│   │   │   ├── config.py      # 配置管理
│   │   │   ├── database.py    # 数据库连接
│   │   │   ├── redis.py       # Redis 连接
│   │   │   └── celery_app.py  # Celery 配置
│   │   ├── models/            # SQLAlchemy 模型
│   │   │   └── paper.py       # Paper, Section, Figure, Table
│   │   ├── schemas/           # Pydantic 模式
│   │   │   └── paper.py       # 请求/响应模型
│   │   ├── services/          # 业务逻辑
│   │   │   ├── llm_service.py      # LLM 调用
│   │   │   ├── vision_service.py   # Vision API
│   │   │   ├── mermaid_service.py  # Mermaid 生成
│   │   │   └── paper_service.py    # 论文服务
│   │   └── tasks/             # Celery 任务
│   │       └── paper_tasks.py # 异步生成任务
│   ├── alembic/               # 数据库迁移
│   │   └── versions/
│   │       └── 002_add_figures_tables.py
│   ├── manual_migration.py    # 手动迁移脚本
│   ├── requirements.txt       # Python 依赖
│   └── README.md
├── frontend/                   # Vue 前端
│   ├── src/
│   │   ├── api/               # API 接口
│   │   │   ├── index.ts       # Axios 配置
│   │   │   └── paper.ts       # 论文 API
│   │   ├── components/        # 公共组件
│   │   │   └── MermaidViewer.vue
│   │   ├── views/             # 页面组件
│   │   │   ├── PaperCreate.vue     # 创建论文(文件上传)
│   │   │   ├── PaperGenerating.vue # 生成进度(WebSocket)
│   │   │   └── PaperDetail.vue     # 论文详情(图表管理)
│   │   ├── router/            # 路由配置
│   │   ├── types/             # TypeScript 类型
│   │   └── main.ts
│   ├── package.json           # Node 依赖
│   └── README.md
├── docker-compose.yml          # Docker 编排
├── Dockerfile.backend          # 后端镜像
├── Dockerfile.celery           # Celery Worker 镜像
├── Dockerfile.frontend         # 前端镜像
└── nginx.conf                  # Nginx 配置
```

## 🗄️ 数据库设计

### papers 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| title | String | 标题 |
| topic | Text | 主题描述 |
| keywords | ARRAY | 关键词 |
| target_word_count | Integer | 目标字数 |
| current_word_count | Integer | 当前字数 |
| language | String | 语言(zh/en) |
| status | String | 状态(draft/generating/completed/failed) |
| created_at | DateTime | 创建时间 |
| updated_at | DateTime | 更新时间 |

### sections 表

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| paper_id | UUID | 外键 → papers.id |
| parent_id | UUID | 父章节 ID |
| title | String | 标题 |
| level | Integer | 层级(1/2/3) |
| order | Integer | 排序 |
| content | Text | 内容 |
| word_count | Integer | 字数 |

### figures 表(新增/修改)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| paper_id | UUID | 外键 → papers.id |
| title | String | 标题 |
| image_url | String | 图片 URL |
| **fig_status** | Enum | **状态:pending/assigned/generated** |
| **description** | Text | **Vision API 识别的描述** |
| **position** | String | **分配的章节位置** |

### tables 表(新增)

| 字段 | 类型 | 说明 |
|------|------|------|
| id | UUID | 主键 |
| paper_id | UUID | 外键 → papers.id |
| title | String | 标题 |
| data | JSON | 表格数据(Excel 解析结果) |
| **table_status** | Enum | **状态:pending/assigned/generated** |
| **description** | Text | **表格内容描述** |
| **position** | String | **分配的章节位置** |

### 枚举类型

```sql
CREATE TYPE figstatus AS ENUM ('pending', 'assigned', 'generated');
CREATE TYPE tablestatus AS ENUM ('pending', 'assigned', 'generated');
```

## 🔄 工作流程

### 1. 创建论文 + 文件上传

```mermaid
sequenceDiagram
    participant U as User
    participant F as Frontend
    participant A as API
    participant DB as PostgreSQL
    participant S3 as Storage

    U->>F: 填写表单 + 上传文件
    F->>A: POST /api/papers (multipart/form-data)
    A->>S3: 保存图片
    A->>A: 解析 Excel 数据
    A->>DB: 创建 Paper
    A->>DB: 创建 Figures (status=pending)
    A->>DB: 创建 Tables (status=pending)
    A-->>F: 返回 Paper
    F->>F: 跳转到 /papers/:id/generating
```

### 2. 生成流程 (Celery 任务)

```mermaid
sequenceDiagram
    participant F as Frontend
    participant WS as WebSocket
    participant C as Celery
    participant V as Vision API
    participant L as LLM
    participant DB as PostgreSQL

    F->>WS: 连接 ws://.../:id
    F->>C: 触发 generate_paper_task
    
    Note over C: Step 1: 初始化
    C->>DB: 更新 Paper.status = generating
    C->>WS: 推送进度 0%
    
    Note over C: Step 2: 图片识别
    C->>V: 批量识别图片
    V-->>C: 返回描述
    C->>DB: 更新 Figure.description
    C->>WS: 推送识别结果 25%
    
    Note over C: Step 3: 生成大纲
    C->>L: 根据 topic + 图表生成大纲
    L-->>C: 返回 Sections
    C->>DB: 创建 Sections
    C->>L: LLM 智能分配图表到章节
    C->>DB: 更新 Figure/Table.position + status=assigned
    C->>WS: 推送进度 50%
    
    Note over C: Step 4: 生成内容
    C->>L: 逐章节生成内容
    C->>DB: 更新 Section.content
    C->>WS: 推送进度 75-100%
    
    C->>DB: 更新 Paper.status = completed
    C->>WS: 推送完成 100%
    WS-->>F: 显示完成
```

### 3. 图表管理

```mermaid
stateDiagram-v2
    [*] --> pending: 上传文件
    pending --> assigned: LLM 分配到章节
    assigned --> generated: 手动/自动生成
    generated --> assigned: 重新分配
    assigned --> pending: 取消分配
```

## 📡 API 端点

### 论文管理

| 方法 | 路径 | 说明 | 请求体 |
|------|------|------|--------|
| POST | /api/papers | 创建论文(支持文件上传) | multipart/form-data |
| GET | /api/papers | 获取论文列表 | - |
| GET | /api/papers/{id} | 获取论文详情 | - |
| PATCH | /api/papers/{id} | 更新论文 | JSON |
| DELETE | /api/papers/{id} | 删除论文 | - |
| POST | /api/papers/{id}/generate | 触发生成任务 | { step } |
| POST | /api/papers/{id}/export | 导出论文 | { format } |

### 图片管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/papers/{id}/figures | 获取图片列表 |
| POST | /api/figures/{id}/generate | 生成图片(替换为 AI 生成) |
| PATCH | /api/figures/{id}/section | 移动图片到指定章节 |

### 表格管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/papers/{id}/tables | 获取表格列表 |
| POST | /api/tables/{id}/generate | 生成表格内容 |
| PATCH | /api/tables/{id}/data | 更新表格数据 |

### 任务管理

| 方法 | 路径 | 说明 |
|------|------|------|
| GET | /api/tasks/{id} | 查询任务状态 |
| POST | /api/tasks/{id}/cancel | 取消任务 |

### WebSocket

| 路径 | 说明 |
|------|------|
| ws://host/api/ws/papers/{id} | 实时推送生成进度 |

## 🎨 前端页面

### 1. PaperCreate.vue - 创建论文

**功能**:
- 表单输入:标题、主题、关键词、目标字数、语言
- 图片上传:多张图片,预览,拖拽上传
- 表格上传:支持 .xlsx, .xls, .csv

**关键代码**:
```typescript
// FormData 提交
const formData = new FormData()
formData.append('title', form.title)
formData.append('topic', form.topic)
imageFiles.forEach(file => formData.append('images', file.raw))
tableFiles.forEach(file => formData.append('tables', file.raw))

const paper = await createPaperWithFiles(formData)
router.push(`/papers/${paper.id}/generating`)
```

### 2. PaperGenerating.vue - 生成进度

**功能**:
- WebSocket 实时连接
- 进度条动态更新
- 4 步骤状态显示
- 图片识别结果展示(缩略图 + 描述)
- 取消生成功能

**关键代码**:
```typescript
const ws = new WebSocket(`ws://localhost:8000/api/ws/papers/${paperId}`)

ws.onmessage = (event) => {
  const data = JSON.parse(event.data)
  progress.value = data.progress
  steps.value[stepIndex].status = data.status
  
  // 图片识别结果
  if (data.step === '图片识别' && data.result) {
    steps.value[stepIndex].result = data.result
  }
}
```

### 3. PaperDetail.vue - 论文详情

**功能**:
- 左侧:章节树状结构
- 右侧:
  - 论文基本信息
  - 图片管理(网格布局,状态标签,生成/移动按钮)
  - 表格管理(列表布局,状态标签,生成/查看按钮)
- 导出 Word 文档
- 删除论文

**关键代码**:
```typescript
// 生成图片
const handleGenerateFigure = async (figureId: string) => {
  await generateFigure(figureId)
  await loadFigures()  // 刷新列表
}

// 移动图片
const handleMoveFigure = async (figureId: string, sectionId: string) => {
  await moveFigureToSection(figureId, sectionId)
  await loadFigures()
}
```

### 4. MermaidViewer.vue - 图表查看器

**功能**:
- 渲染 Mermaid 代码为 SVG
- 缩放控制(放大/缩小/重置)
- 下载为 PNG 图片
- 主题切换

**关键代码**:
```typescript
import mermaid from 'mermaid'

const renderDiagram = async () => {
  const { svg } = await mermaid.render(id, props.code)
  renderedSvg.value = svg
}
```

## 🔧 部署指南

### 开发环境

#### 1. 后端

```bash
cd web/backend

# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt

# 配置环境变量(.env)
DATABASE_URL=postgresql://user:pass@localhost:5432/aiwrite
REDIS_URL=redis://localhost:6379/0
OPENAI_API_KEY=your_key

# 运行数据库迁移
alembic upgrade head
# 或使用手动迁移脚本
python manual_migration.py

# 启动 FastAPI 服务
uvicorn app.main:app --reload --port 8000

# 启动 Celery Worker(新终端)
celery -A app.core.celery_app worker --loglevel=info
```

#### 2. 前端

```bash
cd web/frontend

# 安装依赖
npm install

# 启动开发服务器
npm run dev  # http://localhost:5173
```

### 生产环境(Docker)

```bash
cd web

# 构建并启动所有服务
docker-compose up -d

# 服务清单:
# - backend: FastAPI (端口 8000)
# - celery: Celery Worker
# - frontend: Nginx + Vue (端口 80)
# - postgres: PostgreSQL (端口 5432)
# - redis: Redis (端口 6379)
```

**docker-compose.yml**:
```yaml
version: '3.8'
services:
  postgres:
    image: postgres:16
    environment:
      POSTGRES_DB: aiwrite
      POSTGRES_USER: aiwrite
      POSTGRES_PASSWORD: aiwrite_password
    volumes:
      - postgres_data:/var/lib/postgresql/data
    
  redis:
    image: redis:7-alpine
    
  backend:
    build:
      context: .
      dockerfile: Dockerfile.backend
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://aiwrite:aiwrite_password@postgres:5432/aiwrite
      REDIS_URL: redis://redis:6379/0
    depends_on:
      - postgres
      - redis
      
  celery:
    build:
      context: .
      dockerfile: Dockerfile.celery
    environment:
      DATABASE_URL: postgresql://aiwrite:aiwrite_password@postgres:5432/aiwrite
      REDIS_URL: redis://redis:6379/0
    depends_on:
      - postgres
      - redis
      
  frontend:
    build:
      context: .
      dockerfile: Dockerfile.frontend
    ports:
      - "80:80"
    depends_on:
      - backend

volumes:
  postgres_data:
```

## ✅ 完成清单

### 后端 ✅

- [x] 数据库模型(Paper, Section, Figure, Table)
- [x] 数据库迁移(手动脚本解决 enum 冲突)
- [x] API 端点(CRUD + 文件上传)
- [x] 文件上传处理(multipart/form-data)
- [x] Vision API 集成(图片识别)
- [x] Excel 解析(pandas)
- [x] Celery 异步任务(4 步骤生成)
- [x] WebSocket 实时推送
- [x] 图表智能分配(LLM)
- [x] 状态机管理(pending → assigned → generated)

### 前端 ✅

- [x] PaperCreate.vue(文件上传 UI)
- [x] PaperGenerating.vue(实时进度)
- [x] PaperDetail.vue(图表管理)
- [x] MermaidViewer.vue(图表渲染)
- [x] API 接口封装
- [x] TypeScript 类型定义
- [x] 路由配置
- [x] 样式优化

### 文档 ✅

- [x] 后端实现总结(IMPLEMENTATION_SUMMARY.md)
- [x] 前端 README
- [x] 完整实现总结(本文档)

## 🚀 下一步改进

### 功能增强

1. **批量操作**
   - 批量上传图片
   - 批量生成图表
   - 批量移动到章节

2. **编辑器**
   - 富文本编辑器
   - Markdown 支持
   - 实时协作

3. **模板系统**
   - 论文模板库
   - 自定义模板
   - 样式预设

4. **AI 增强**
   - 论文质量评分
   - 语法检查
   - 查重功能

### 性能优化

1. **缓存**
   - Redis 缓存热点数据
   - 浏览器缓存静态资源

2. **并发**
   - 并行生成章节
   - 批量识别图片

3. **CDN**
   - 图片 CDN
   - 静态资源 CDN

### 监控运维

1. **日志**
   - 结构化日志
   - 日志聚合(ELK)

2. **监控**
   - Prometheus + Grafana
   - 性能指标
   - 错误追踪

3. **告警**
   - 任务失败告警
   - 性能异常告警

## 📞 联系方式

- 项目仓库: https://github.com/your-repo/aiwrite
- 文档: https://docs.aiwrite.com
- 问题反馈: https://github.com/your-repo/aiwrite/issues

## 📄 许可证

MIT License

---

**完成时间**: 2024-01
**版本**: v1.0.0
**维护者**: AIWrite Team
