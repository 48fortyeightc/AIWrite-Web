import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import type { Paper, Task } from '@/types/paper'
import * as paperApi from '@/api/paper'

export const usePaperStore = defineStore('paper', () => {
  // 状态
  const papers = ref<Paper[]>([])
  const currentPaper = ref<Paper | null>(null)
  const currentTask = ref<Task | null>(null)
  const loading = ref(false)
  const generating = ref(false)
  const progressMessage = ref('')
  
  // WebSocket 连接
  let ws: WebSocket | null = null
  let reconnectTimer: ReturnType<typeof setTimeout> | null = null
  
  // 计算属性
  const hasPapers = computed(() => papers.value.length > 0)
  const progress = computed(() => currentTask.value?.progress || 0)
  
  // 操作
  async function fetchPapers() {
    loading.value = true
    try {
      papers.value = await paperApi.getPapers()
    } finally {
      loading.value = false
    }
  }
  
  async function fetchPaper(id: string) {
    loading.value = true
    try {
      currentPaper.value = await paperApi.getPaper(id)
      // 连接 WebSocket
      connectWebSocket(id)
    } finally {
      loading.value = false
    }
  }
  
  async function createPaper(data: Parameters<typeof paperApi.createPaper>[0]) {
    loading.value = true
    try {
      const paper = await paperApi.createPaper(data)
      papers.value.unshift(paper)
      return paper
    } finally {
      loading.value = false
    }
  }
  
  async function deletePaper(id: string) {
    await paperApi.deletePaper(id)
    papers.value = papers.value.filter(p => p.id !== id)
  }
  
  async function generate(step: 'outline' | 'draft' | 'refine' | 'figures', sectionIds?: string[]) {
    if (!currentPaper.value) return
    
    generating.value = true
    progressMessage.value = '正在启动任务...'
    
    try {
      const task = await paperApi.generatePaper(currentPaper.value.id, {
        step,
        section_ids: sectionIds,
      })
      currentTask.value = task
      
      // 确保 WebSocket 已连接
      if (!ws || ws.readyState !== WebSocket.OPEN) {
        connectWebSocket(currentPaper.value.id)
      }
      
      // 轮询任务状态作为备份
      await pollTask(task.id)
    } finally {
      generating.value = false
      progressMessage.value = ''
    }
  }
  
  function connectWebSocket(paperId: string) {
    // 关闭现有连接
    disconnectWebSocket()
    
    const wsUrl = `ws://${window.location.hostname}:8000/api/ws/papers/${paperId}`
    ws = new WebSocket(wsUrl)
    
    ws.onopen = () => {
      console.log('WebSocket connected')
    }
    
    ws.onmessage = (event) => {
      try {
        const data = JSON.parse(event.data)
        handleWebSocketMessage(data)
      } catch (e) {
        console.error('Failed to parse WebSocket message:', e)
      }
    }
    
    ws.onclose = () => {
      console.log('WebSocket disconnected')
      // 如果正在生成中，尝试重连
      if (generating.value && currentPaper.value) {
        reconnectTimer = setTimeout(() => {
          if (currentPaper.value) {
            connectWebSocket(currentPaper.value.id)
          }
        }, 3000)
      }
    }
    
    ws.onerror = (error) => {
      console.error('WebSocket error:', error)
    }
  }
  
  function disconnectWebSocket() {
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
    if (ws) {
      ws.close()
      ws = null
    }
  }
  
  function handleWebSocketMessage(data: any) {
    if (data.type === 'progress') {
      // 更新进度
      if (currentTask.value) {
        currentTask.value.progress = data.progress || data.data?.progress || 0
        currentTask.value.message = data.message || data.data?.message || ''
        currentTask.value.status = data.status || data.data?.status || 'running'
      }
      progressMessage.value = data.message || data.data?.message || ''
      
      // 如果任务完成，刷新论文数据
      const status = data.status || data.data?.status
      if (status === 'completed' || status === 'failed') {
        if (currentPaper.value) {
          fetchPaper(currentPaper.value.id)
        }
        if (status === 'completed') {
          generating.value = false
        }
      }
    } else if (data.type === 'pong') {
      // 心跳响应
    }
  }
  
  async function pollTask(taskId: string) {
    const poll = async () => {
      const task = await paperApi.getTask(taskId)
      currentTask.value = task
      
      if (task.status === 'running' || task.status === 'pending') {
        setTimeout(poll, 2000)
      } else {
        // 任务完成，刷新论文数据
        if (currentPaper.value) {
          await fetchPaper(currentPaper.value.id)
        }
      }
    }
    await poll()
  }
  
  function reset() {
    disconnectWebSocket()
    currentPaper.value = null
    currentTask.value = null
    progressMessage.value = ''
  }
  
  return {
    papers,
    currentPaper,
    currentTask,
    loading,
    generating,
    hasPapers,
    progress,
    progressMessage,
    fetchPapers,
    fetchPaper,
    createPaper,
    deletePaper,
    generate,
    connectWebSocket,
    disconnectWebSocket,
    reset,
  }
})
