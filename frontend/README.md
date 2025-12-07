# AIWrite Frontend

基于 Vue 3 + TypeScript + Element Plus 的论文生成前端应用。

## 功能特性

### 1. 论文创建 (PaperCreate.vue)
- 📝 支持输入论文基本信息(标题、主题、关键词、目标字数、语言)
- 🖼️ 支持上传多张图片,自动识别图表内容
- 📊 支持上传 Excel 表格文件(.xlsx, .xls, .csv)
- ✅ 完整的表单验证
- 🎨 图片预览功能

### 2. 生成进度页面 (PaperGenerating.vue)
- 📡 WebSocket 实时连接
- 📊 动态进度条显示
- 🔄 4 步骤状态追踪:初始化、图片识别、生成大纲、生成内容
- 🖼️ 图片识别结果实时展示(缩略图 + 描述)
- ⏸️ 支持取消生成任务
- ✅ 生成完成后跳转到详情页

### 3. 论文详情页面 (PaperDetail.vue)
- 📑 章节树状结构展示
- 🖼️ 图片管理:
  - 状态标签(待处理/已分配/已生成)
  - 手动触发图片生成
  - 移动图片到指定章节
  - 图片预览
- 📊 表格管理:
  - 状态标签(待处理/已分配/已生成)
  - 手动触发表格生成
  - 查看表格数据
- 📤 导出论文为 Word 文档
- 🗑️ 删除论文

### 4. Mermaid 图表查看器 (MermaidViewer.vue)
- 📊 渲染 Mermaid 图表
- 🔍 缩放控制(放大/缩小/重置)
- 💾 下载为 PNG 图片
- 🎨 支持多种主题(default/dark/forest/neutral)
- ⚠️ 错误处理和显示

## 技术栈

- **框架**: Vue 3.4 (Composition API + `<script setup>`)
- **语言**: TypeScript 5.3
- **UI 组件**: Element Plus 2.5
- **图标**: @element-plus/icons-vue
- **路由**: Vue Router 4.2
- **状态管理**: Pinia 2.1
- **HTTP 客户端**: Axios 1.6
- **图表渲染**: Mermaid 10.6
- **构建工具**: Vite 5.0
- **样式**: SCSS

## 项目结构

```
frontend/
├── src/
│   ├── api/              # API 接口
│   │   ├── index.ts      # Axios 实例配置
│   │   └── paper.ts      # 论文相关 API
│   ├── components/       # 公共组件
│   │   └── MermaidViewer.vue
│   ├── router/           # 路由配置
│   │   └── index.ts
│   ├── stores/           # Pinia 状态管理
│   ├── styles/           # 全局样式
│   ├── types/            # TypeScript 类型定义
│   │   └── paper.ts
│   ├── views/            # 页面组件
│   │   ├── PaperCreate.vue      # 创建论文
│   │   ├── PaperGenerating.vue  # 生成进度
│   │   ├── PaperDetail.vue      # 论文详情
│   │   └── ...
│   ├── App.vue
│   └── main.ts
├── package.json
├── tsconfig.json
├── vite.config.ts
└── index.html
```

## 快速开始

### 1. 安装依赖

```bash
cd frontend
npm install
```

### 2. 启动开发服务器

```bash
npm run dev
```

访问 http://localhost:5173

### 3. 构建生产版本

```bash
npm run build
```

构建产物在 `dist/` 目录。

## API 接口

### 基础配置

```typescript
// src/api/index.ts
const api = axios.create({
  baseURL: 'http://localhost:8000/api',
  timeout: 30000
})
```

### 论文相关

```typescript
// 创建论文(带文件上传)
createPaperWithFiles(formData: FormData): Promise<Paper>

// 获取论文列表
getPapers(params?: { skip?: number; limit?: number; status?: string }): Promise<Paper[]>

// 获取论文详情
getPaper(id: string): Promise<Paper>

// 更新论文
updatePaper(id: string, data: PaperUpdate): Promise<Paper>

// 删除论文
deletePaper(id: string): Promise<void>

// 生成论文
generatePaper(id: string, data: GenerateRequest): Promise<Task>

// 获取章节
getSections(paperId: string, level?: number): Promise<Section[]>

// 导出论文
exportPaper(id: string, data: ExportRequest): Promise<{ url: string }>
```

### 图表管理

```typescript
// 获取图片列表
getFigures(paperId: string): Promise<Figure[]>

// 生成图片
generateFigure(figureId: string): Promise<{ message: string }>

// 移动图片到章节
moveFigureToSection(figureId: string, sectionId: string): Promise<{ message: string }>

// 获取表格列表
getTables(paperId: string): Promise<Table[]>

// 生成表格
generateTable(tableId: string): Promise<{ message: string }>

// 更新表格数据
updateTableData(tableId: string, data: any): Promise<{ message: string }>
```

## WebSocket 连接

### 生成进度实时推送

```typescript
const ws = new WebSocket(`ws://localhost:8000/api/ws/papers/${paperId}`)

ws.onmessage = (event) => {
  const data = JSON.parse(event.data)
  // data 结构:
  // {
  //   paper_info: { title, topic, target_word_count },
  //   progress: 0-100,
  //   step: '初始化' | '图片识别' | '生成大纲' | '生成内容',
  //   status: 'pending' | 'processing' | 'completed' | 'failed',
  //   message: string,
  //   result: any  // 图片识别步骤的识别结果
  // }
}
```

## 类型定义

### Paper

```typescript
interface Paper {
  id: string
  title: string
  topic: string
  keywords?: string[]
  target_word_count: number
  current_word_count?: number
  language?: string
  status: 'draft' | 'generating' | 'completed' | 'failed'
  sections?: Section[]
  figures?: Figure[]
  tables?: Table[]
  created_at: string
  updated_at: string
}
```

### Figure

```typescript
interface Figure {
  id: string
  title?: string
  description?: string
  image_url: string
  fig_status: 'pending' | 'assigned' | 'generated'
  position?: string  // 章节位置
}
```

### Table

```typescript
interface Table {
  id: string
  title?: string
  description?: string
  data?: any[]
  table_status: 'pending' | 'assigned' | 'generated'
}
```

## 使用流程

### 1. 创建论文

1. 访问 `/papers/new`
2. 填写论文基本信息
3. 上传图片(可选)
4. 上传表格文件(可选)
5. 点击"创建论文"

### 2. 查看生成进度

1. 创建成功后自动跳转到 `/papers/:id/generating`
2. 实时查看生成进度
3. 查看图片识别结果
4. 可以随时取消生成
5. 生成完成后点击"查看论文"

### 3. 管理论文

1. 在详情页 `/papers/:id` 查看论文结构
2. 左侧查看章节树
3. 右侧管理图片和表格:
   - 手动触发生成
   - 移动到指定章节
   - 查看表格数据
4. 导出为 Word 文档

## 开发注意事项

### 1. 文件上传

- 使用 `FormData` 发送 `multipart/form-data` 请求
- 设置正确的 `Content-Type` header
- 图片支持常见格式:jpg, png, gif, bmp
- 表格支持:.xlsx, .xls, .csv

### 2. WebSocket

- 确保后端 WebSocket 端点可用
- 处理连接错误和重连逻辑
- 组件卸载时关闭连接

### 3. Mermaid 渲染

- 安装 `mermaid` 依赖:`npm install mermaid`
- 初始化配置:`mermaid.initialize({ startOnLoad: false })`
- 异步渲染:`await mermaid.render(id, code)`

### 4. 样式

- 使用 SCSS 编写组件样式
- 使用 `scoped` 避免样式污染
- 复用 Element Plus 的主题变量

## 环境变量

创建 `.env.development` 和 `.env.production`:

```env
# API 基础 URL
VITE_API_BASE_URL=http://localhost:8000/api

# WebSocket URL
VITE_WS_BASE_URL=ws://localhost:8000/api
```

使用:

```typescript
const apiBaseUrl = import.meta.env.VITE_API_BASE_URL
```

## 常见问题

### 1. 文件上传失败

- 检查文件大小是否超过限制
- 检查文件类型是否支持
- 检查后端 CORS 配置

### 2. WebSocket 连接失败

- 检查后端 WebSocket 服务是否启动
- 检查 URL 是否正确(`ws://` 而不是 `http://`)
- 检查防火墙设置

### 3. Mermaid 渲染错误

- 检查语法是否正确
- 查看浏览器控制台错误信息
- 尝试在 [Mermaid Live Editor](https://mermaid.live/) 验证

## 性能优化

- ✅ 路由懒加载
- ✅ 组件按需导入
- ✅ 图片懒加载
- ✅ 防抖和节流
- ✅ 虚拟滚动(长列表)

## 浏览器支持

- Chrome >= 90
- Firefox >= 88
- Safari >= 14
- Edge >= 90

## License

MIT
