# 生产环境部署指南

## 多用户并发架构

### 当前架构能力

**✅ 已支持多用户:**
- Redis 发布/订阅: 每个论文独立频道 `paper_progress:{paper_id}`
- SQLite 数据库: 事务隔离,多用户安全
- Celery 任务队列: 任务独立执行,互不干扰

**⚠️ 性能瓶颈:**
- Celery Worker 单进程: 同时只能处理1个任务
- uvicorn 单进程: WebSocket 连接有限制

### 生产环境推荐配置

#### 1. Celery Worker 多进程

```powershell
# 启动4个 Worker 进程,并发处理4个任务
celery -A app.core.celery_app worker --loglevel=info --concurrency=4 --pool=threads

# 或者启动多个独立 Worker
celery -A app.core.celery_app worker --loglevel=info --hostname=worker1@%h
celery -A app.core.celery_app worker --loglevel=info --hostname=worker2@%h
```

**优点:**
- 4个用户同时生成论文互不影响
- 提高吞吐量

#### 2. 后端多进程 (可选)

```powershell
# 启动4个 uvicorn worker
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

**注意事项:**
- 需要使用 Redis 作为 WebSocket 消息中间层
- 或者使用 Nginx 做负载均衡 + sticky session

#### 3. 数据库升级 (大规模生产)

当用户量增大时,建议从 SQLite 升级到 PostgreSQL:

```bash
# .env 配置
DATABASE_URL=postgresql+asyncpg://user:pass@localhost:5432/aiwrite
```

**优点:**
- 更好的并发性能
- 支持更多连接
- 更强的数据完整性

### 容量规划

| 用户数 | Celery Workers | uvicorn Workers | 数据库 | Redis |
|--------|----------------|-----------------|--------|-------|
| 1-10   | 1              | 1               | SQLite | ✅    |
| 10-50  | 4              | 2               | SQLite/PG | ✅ |
| 50-200 | 8-16           | 4               | PostgreSQL | ✅ |
| 200+   | 16+            | 8+              | PostgreSQL | ✅ |

### 监控和稳定性

#### 1. 任务超时保护

已配置在 `celery_app.py`:
```python
task_time_limit=3600  # 1小时超时
```

#### 2. 错误处理

- ✅ Redis 连接失败不影响任务执行
- ✅ WebSocket 断开自动清理
- ✅ 数据库事务保证一致性

#### 3. 日志监控

```powershell
# 查看 Celery 日志
celery -A app.core.celery_app events

# 查看 uvicorn 日志
uvicorn app.main:app --log-level info
```

### Docker 生产部署

使用 Docker Compose 一键部署:

```bash
# 生产环境配置
docker-compose -f docker-compose.prod.yml up -d

# 扩展 Celery Workers
docker-compose -f docker-compose.prod.yml up -d --scale celery=4
```

### 常见问题

**Q: 多个用户同时生成会互相影响吗?**
A: 不会。每个任务独立执行,进度独立推送。

**Q: 一个用户生成很慢会阻塞其他用户吗?**
A: 单 Worker 时会排队。增加 Worker 数量即可解决。

**Q: WebSocket 连接数有限制吗?**
A: 单进程约支持 1000+ 连接。需要更多可用多进程+负载均衡。

**Q: 数据库会成为瓶颈吗?**
A: SQLite 适合 <50 并发用户。超过建议用 PostgreSQL。

### 性能优化建议

1. **使用 Redis 缓存**
   - 缓存论文列表
   - 缓存用户信息

2. **CDN 加速**
   - 前端静态资源
   - 生成的图片

3. **异步优化**
   - 图片生成并行化
   - 章节生成批处理

4. **数据库索引**
   - paper_id, task_id 已建索引
   - 添加 created_at 索引用于排序

## 总结

当前架构在**开发和小规模生产**环境完全可用:
- ✅ 支持多用户独立使用
- ✅ 任务隔离,互不干扰
- ⚠️ 并发性能受 Worker 数量限制

扩展建议:
1. 增加 Celery Worker 进程数
2. 用户量大时升级到 PostgreSQL
3. 使用 Docker 简化部署和扩展
