# 🚀 AIWrite Web 部署检查清单

## 📋 部署前检查

### 1. 环境准备

- [ ] Python 3.11+ 已安装
- [ ] Node.js 18+ 已安装
- [ ] PostgreSQL 15+ 已安装并运行
- [ ] Redis 7+ 已安装并运行
- [ ] Docker & Docker Compose 已安装(生产环境)

### 2. 数据库配置

- [ ] 创建数据库:`CREATE DATABASE aiwrite;`
- [ ] 配置数据库连接字符串
- [ ] 运行数据库迁移:`python manual_migration.py`
- [ ] 验证表结构:papers, sections, figures, tables
- [ ] 验证枚举类型:figstatus, tablestatus

### 3. 后端配置

#### 环境变量(.env)

```bash
# 数据库
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/aiwrite

# Redis
REDIS_URL=redis://localhost:6379/0
CELERY_BROKER_URL=redis://localhost:6379/1
CELERY_RESULT_BACKEND=redis://localhost:6379/2

# LLM API
LLM_API_KEY=your_api_key
LLM_BASE_URL=https://ark.cn-beijing.volces.com/api/v3
LLM_MODEL=your_model_name

# Vision API
VISION_API_KEY=your_vision_key
VISION_ENDPOINT=https://your-endpoint.openai.azure.com/

# 文件存储
UPLOAD_DIR=./uploads
MAX_UPLOAD_SIZE=10485760  # 10MB

# CORS
CORS_ORIGINS=["http://localhost:5173","http://localhost:80"]
```

#### 检查项

- [ ] 所有环境变量已配置
- [ ] API Keys 有效且有配额
- [ ] 上传目录存在且有写权限
- [ ] 依赖包已安装:`pip install -r requirements.txt`

### 4. Celery 配置

- [ ] Celery Worker 可以启动
- [ ] 测试 Celery 连接:`celery -A app.core.celery_app inspect ping`
- [ ] 测试任务队列:`celery -A app.core.celery_app inspect active`
- [ ] (可选)配置 Celery Beat 定时任务

### 5. 前端配置

#### 环境变量(.env)

```bash
# 开发环境
VITE_API_BASE_URL=http://localhost:8000/api
VITE_WS_BASE_URL=ws://localhost:8000/api

# 生产环境
VITE_API_BASE_URL=https://api.yourdomain.com/api
VITE_WS_BASE_URL=wss://api.yourdomain.com/api
```

#### 检查项

- [ ] 依赖包已安装:`npm install`
- [ ] API 地址配置正确
- [ ] 构建成功:`npm run build`
- [ ] 预览正常:`npm run preview`

## 🧪 功能测试

### 后端 API 测试

```bash
cd backend

# 运行单元测试
pytest tests/

# 运行完整流程测试
python test_complete_workflow.py

# 测试 API 端点
curl http://localhost:8000/api/papers
curl http://localhost:8000/api/health
```

- [ ] 所有单元测试通过
- [ ] 完整流程测试通过
- [ ] API 端点响应正常
- [ ] WebSocket 连接正常

### 前端功能测试

- [ ] 页面正常加载
- [ ] 创建论文表单工作正常
- [ ] 文件上传功能正常
- [ ] 图片预览功能正常
- [ ] 生成进度页面实时更新
- [ ] 论文详情页面显示正常
- [ ] 图表管理功能正常
- [ ] Mermaid 图表渲染正常

### 集成测试

- [ ] 创建论文 → 上传文件 → 触发生成 → 查看进度 → 查看结果
- [ ] 图片识别结果正确显示
- [ ] 图表智能分配到章节
- [ ] 手动生成图表功能正常
- [ ] 移动图表到其他章节
- [ ] 导出 Word 文档成功

## 🐳 Docker 部署

### 构建镜像

```bash
cd web

# 构建后端镜像
docker build -t aiwrite-backend:latest -f Dockerfile.backend ..

# 构建 Celery 镜像
docker build -t aiwrite-celery:latest -f Dockerfile.celery ..

# 构建前端镜像
docker build -t aiwrite-frontend:latest -f Dockerfile.frontend .
```

- [ ] 所有镜像构建成功
- [ ] 镜像大小合理(< 500MB)
- [ ] 镜像可以正常启动

### 启动服务

```bash
# 启动所有服务
docker-compose up -d

# 查看服务状态
docker-compose ps

# 查看日志
docker-compose logs -f
```

- [ ] 所有服务启动成功
- [ ] 健康检查通过
- [ ] 服务间通信正常
- [ ] 日志无错误

### 服务检查

```bash
# 检查数据库
docker exec -it aiwrite-postgres psql -U postgres -d aiwrite -c "\dt"

# 检查 Redis
docker exec -it aiwrite-redis redis-cli ping

# 检查后端
curl http://localhost:8000/api/health

# 检查前端
curl http://localhost:80
```

- [ ] 数据库表存在
- [ ] Redis 响应正常
- [ ] 后端 API 可访问
- [ ] 前端页面可访问

## 🔒 安全检查

### 后端安全

- [ ] API Key 不在代码中硬编码
- [ ] 数据库密码强度足够
- [ ] CORS 配置正确
- [ ] 文件上传有大小限制
- [ ] 文件类型验证
- [ ] SQL 注入防护(使用 ORM)
- [ ] XSS 防护

### 前端安全

- [ ] API Key 不在前端代码中
- [ ] 环境变量正确使用
- [ ] 依赖包无已知漏洞:`npm audit`
- [ ] HTTPS 启用(生产环境)

## 📊 性能检查

### 后端性能

- [ ] API 响应时间 < 200ms
- [ ] 文件上传速度正常
- [ ] Celery 任务执行时间合理
- [ ] 数据库查询优化(索引)
- [ ] Redis 缓存有效

### 前端性能

- [ ] 首屏加载时间 < 2s
- [ ] 资源加载优化(gzip/brotli)
- [ ] 图片懒加载
- [ ] 路由懒加载
- [ ] 构建产物大小合理

## 📝 日志配置

### 后端日志

```python
# app/core/logging.py
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('logs/app.log'),
        logging.StreamHandler()
    ]
)
```

- [ ] 日志级别配置正确
- [ ] 日志文件正常写入
- [ ] 敏感信息已脱敏
- [ ] 日志轮转配置(logrotate)

### Celery 日志

- [ ] Celery Worker 日志输出
- [ ] 任务执行日志
- [ ] 错误堆栈追踪

## 🔍 监控配置

### 健康检查

```python
# 后端健康检查端点
@app.get("/api/health")
async def health_check():
    return {
        "status": "ok",
        "database": await check_db(),
        "redis": await check_redis(),
        "celery": await check_celery()
    }
```

- [ ] 健康检查端点可用
- [ ] 数据库连接检查
- [ ] Redis 连接检查
- [ ] Celery Worker 检查

### 指标监控(可选)

- [ ] Prometheus metrics 暴露
- [ ] Grafana 仪表板配置
- [ ] 告警规则配置

## 🚀 生产环境部署

### Nginx 配置

```nginx
upstream backend {
    server backend:8000;
}

server {
    listen 80;
    server_name yourdomain.com;

    # 前端静态文件
    location / {
        root /usr/share/nginx/html;
        try_files $uri $uri/ /index.html;
    }

    # API 反向代理
    location /api {
        proxy_pass http://backend;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket 反向代理
    location /api/ws {
        proxy_pass http://backend;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
}
```

- [ ] Nginx 配置正确
- [ ] 反向代理工作正常
- [ ] WebSocket 代理正常
- [ ] HTTPS 证书配置(Let's Encrypt)

### 域名与 DNS

- [ ] 域名已注册
- [ ] DNS 记录已配置(A/CNAME)
- [ ] SSL 证书已申请
- [ ] HTTPS 强制跳转

### 备份策略

- [ ] 数据库定期备份(pg_dump)
- [ ] 上传文件定期备份
- [ ] 备份文件异地存储
- [ ] 恢复流程已测试

## ✅ 最终检查

### 功能完整性

- [ ] 所有核心功能正常
- [ ] 用户体验流畅
- [ ] 错误处理完善
- [ ] 性能满足要求

### 文档完整性

- [ ] README.md 完整
- [ ] API 文档生成(Swagger)
- [ ] 部署文档详细
- [ ] 故障排查指南

### 团队准备

- [ ] 开发团队培训完成
- [ ] 运维团队交接完成
- [ ] 应急联系方式确认
- [ ] 上线时间窗口确认

## 🎉 上线清单

### 上线前

- [ ] 通知用户维护时间
- [ ] 备份当前数据
- [ ] 准备回滚方案
- [ ] 监控告警配置就绪

### 上线时

- [ ] 停止旧服务
- [ ] 部署新版本
- [ ] 运行数据库迁移
- [ ] 启动新服务
- [ ] 健康检查通过

### 上线后

- [ ] 监控服务状态 30 分钟
- [ ] 执行冒烟测试
- [ ] 检查错误日志
- [ ] 通知用户上线完成

## 📞 支持联系

### 紧急联系

- 后端负责人: xxx@example.com
- 前端负责人: xxx@example.com
- 运维负责人: xxx@example.com
- 项目经理: xxx@example.com

### 故障处理

1. 发现问题 → 立即通知团队
2. 评估影响范围
3. 决定是否回滚
4. 修复问题
5. 重新上线
6. 复盘总结

---

**检查完成时间**: __________
**检查人员**: __________
**签字确认**: __________
