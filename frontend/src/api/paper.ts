import api from './index'
import type { Paper, PaperCreate, PaperUpdate, Section, Task, GenerateRequest, ExportRequest } from '@/types/paper'

// 论文 CRUD
export const createPaper = (data: PaperCreate): Promise<Paper> => 
  api.post('/papers', data)

export const createPaperWithFiles = (formData: FormData): Promise<Paper> => 
  api.post('/papers', formData)

export const getPapers = (params?: { skip?: number; limit?: number; status?: string }): Promise<Paper[]> => 
  api.get('/papers', { params })

export const getPaper = (id: string): Promise<Paper> => 
  api.get(`/papers/${id}`)

export const updatePaper = (id: string, data: PaperUpdate): Promise<Paper> => 
  api.patch(`/papers/${id}`, data)

export const deletePaper = (id: string): Promise<void> => 
  api.delete(`/papers/${id}`)

// 生成
export const generatePaper = (id: string, data: GenerateRequest): Promise<Task> => 
  api.post(`/papers/${id}/generate`, data)

// 章节
export const getSections = (paperId: string, level?: number): Promise<Section[]> => 
  api.get(`/papers/${paperId}/sections`, { params: { level } })

// 任务
export const getTask = (taskId: string): Promise<Task> => 
  api.get(`/tasks/${taskId}`)

export const cancelTask = (taskId: string): Promise<{ message: string }> => 
  api.post(`/tasks/${taskId}/cancel`)

// 导出
export const exportPaper = (id: string, data: ExportRequest): Promise<{ url: string }> => 
  api.post(`/papers/${id}/export`, data)

// 图表管理
export const getFigures = (paperId: string): Promise<any[]> => 
  api.get(`/papers/${paperId}/figures`)

export const generateFigure = (figureId: string): Promise<{ message: string }> => 
  api.post(`/figures/${figureId}/generate`)

export const moveFigureToSection = (figureId: string, sectionId: string): Promise<{ message: string }> => 
  api.patch(`/figures/${figureId}/section`, { section_id: sectionId })

export const getTables = (paperId: string): Promise<any[]> => 
  api.get(`/papers/${paperId}/tables`)

export const generateTable = (tableId: string): Promise<{ message: string }> => 
  api.post(`/tables/${tableId}/generate`)

export const updateTableData = (tableId: string, data: any): Promise<{ message: string }> => 
  api.patch(`/tables/${tableId}/data`, { data })
