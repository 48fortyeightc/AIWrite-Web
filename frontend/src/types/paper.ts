// 论文状态
export type PaperStatus = 'draft' | 'generating' | 'completed' | 'failed'

// 任务状态
export type TaskStatus = 'pending' | 'running' | 'completed' | 'failed'

// 图表类型
export type FigureType = 'flowchart' | 'sequence' | 'class' | 'er' | 'gantt' | 'pie' | 'mindmap' | 'other'

// 图片状态
export type FigStatus = 'uploaded' | 'matched' | 'ai_generate' | 'generated'

// 表格状态
export type TableStatus = 'pending' | 'generated' | 'manual'

// 论文
export interface Paper {
  id: string
  title: string
  topic: string
  keywords?: string
  abstract?: string
  status: PaperStatus
  word_count: number
  target_word_count: number
  language?: string
  config?: Record<string, unknown>
  created_at: string
  updated_at: string
  sections: Section[]
  figures: Figure[]
  tables: Table[]
}

// 创建论文
export interface PaperCreate {
  title: string
  topic: string
  keywords?: string
  target_word_count?: number
  config?: Record<string, unknown>
}

// 更新论文
export interface PaperUpdate {
  title?: string
  topic?: string
  keywords?: string
  abstract?: string
  target_word_count?: number
  config?: Record<string, unknown>
}

// 章节
export interface Section {
  id: string
  paper_id: string
  parent_id?: string
  number: string
  title: string
  level: number
  order: number
  outline?: string
  draft?: string
  refined?: string
  final?: string
  target_words: number
  actual_words: number
  is_draft_done: boolean
  is_refined_done: boolean
  created_at: string
  updated_at: string
}

// 图表
export interface Figure {
  id: string
  paper_id: string
  section_id?: string
  figure_id: string
  caption: string
  figure_type?: FigureType
  fig_status: FigStatus
  mermaid_code?: string
  image_path?: string
  description?: string
  position?: string
  created_at: string
  updated_at: string
}

// 表格
export interface Table {
  id: string
  paper_id: string
  section_id?: string
  table_id: string
  caption: string
  table_status: TableStatus
  content?: string
  description?: string
  file_path?: string
  created_at: string
  updated_at: string
}

// 任务
export interface Task {
  id: string
  paper_id: string
  celery_task_id?: string
  task_type: string
  status: TaskStatus
  progress: number
  message?: string
  error?: string
  result?: Record<string, unknown>
  created_at: string
  started_at?: string
  completed_at?: string
}

// 生成请求
export interface GenerateRequest {
  step: 'outline' | 'draft' | 'refine' | 'figures'
  section_ids?: string[]
}

// 导出请求
export interface ExportRequest {
  format: 'word' | 'latex' | 'pdf'
  include_figures?: boolean
}
