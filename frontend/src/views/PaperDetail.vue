<template>
  <div class="paper-detail" v-loading="store.loading">
    <template v-if="paper">
      <!-- 头部信息 -->
      <div class="card">
        <div class="card-header">
          <div>
            <h2>{{ paper.title }}</h2>
            <el-tag :type="statusType" style="margin-top: 8px;">
              {{ statusText }}
            </el-tag>
          </div>
          <div class="actions">
            <el-button-group>
              <el-button 
                type="primary" 
                @click="handleGenerate('outline')"
                :disabled="store.generating"
                v-if="!hasOutline"
              >
                生成大纲
              </el-button>
              <el-button 
                type="primary" 
                @click="handleGenerate('draft')"
                :disabled="store.generating || !hasOutline"
                v-if="hasOutline && !isDraftDone"
              >
                生成论文
              </el-button>
              <el-button 
                @click="handleExport('word')"
                :disabled="store.generating"
                v-if="isDraftDone"
              >
                导出 Word
              </el-button>
            </el-button-group>
          </div>
        </div>
        
        <el-descriptions :column="3" border>
          <el-descriptions-item label="目标字数">
            {{ paper.target_word_count }} 字
          </el-descriptions-item>
          <el-descriptions-item label="当前字数">
            {{ paper.word_count }} 字
          </el-descriptions-item>
          <el-descriptions-item label="进度">
            {{ Math.round((paper.word_count / paper.target_word_count) * 100) }}%
          </el-descriptions-item>
        </el-descriptions>
      </div>
      
      <!-- 进度 -->
      <div class="card progress-card" v-if="store.generating || store.currentTask">
        <div class="card-header">
          <span>
            <el-icon class="is-loading" v-if="store.generating"><Loading /></el-icon>
            生成进度
          </span>
          <el-tag :type="progressTagType" size="small">
            {{ progressStepText }}
          </el-tag>
        </div>
        <el-progress 
          :percentage="store.progress" 
          :status="taskStatus"
          :stroke-width="20"
          :format="progressFormat"
        />
        <div class="progress-info">
          <p class="progress-message">
            <el-icon v-if="store.generating"><Loading /></el-icon>
            {{ store.progressMessage || store.currentTask?.message || '处理中...' }}
          </p>
          <p class="progress-time" v-if="store.currentTask?.started_at">
            开始时间: {{ formatTime(store.currentTask.started_at) }} | 已用时间: {{ getElapsedTime() }}
          </p>
        </div>
      </div>
      
      <!-- 章节列表 -->
      <div class="card" v-if="paper.sections.length">
        <div class="card-header">
          <span>章节大纲</span>
        </div>
        
        <el-collapse v-model="activeNames">
          <el-collapse-item 
            v-for="section in mainSections" 
            :key="section.id"
            :name="section.id"
          >
            <template #title>
              <div class="section-title">
                <span>{{ section.number }} {{ section.title }}</span>
                <div class="section-status">
                  <el-tag size="small" v-if="section.is_refined_done" type="success">已润色</el-tag>
                  <el-tag size="small" v-else-if="section.is_draft_done" type="warning">已初稿</el-tag>
                  <el-tag size="small" v-else type="info">待生成</el-tag>
                  <span class="word-count">{{ section.actual_words }} 字</span>
                </div>
              </div>
            </template>
            
            <div class="section-content">
              <div v-if="section.refined" v-html="formatContent(section.refined)"></div>
              <div v-else-if="section.draft" v-html="formatContent(section.draft)"></div>
              <div v-else class="no-content">暂无内容</div>
            </div>
          </el-collapse-item>
        </el-collapse>
      </div>
      
      <!-- 图表 -->
      <div class="card" v-if="paper.figures.length">
        <div class="card-header">
          <span>图表列表</span>
        </div>
        
        <el-table :data="paper.figures" stripe>
          <el-table-column prop="figure_id" label="编号" width="100" />
          <el-table-column prop="caption" label="标题" />
          <el-table-column prop="figure_type" label="类型" width="100" />
          <el-table-column label="状态" width="100">
            <template #default="{ row }">
              <el-tag :type="row.mermaid_code ? 'success' : 'info'" size="small">
                {{ row.mermaid_code ? '已生成' : '待生成' }}
              </el-tag>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </template>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Loading } from '@element-plus/icons-vue'
import { usePaperStore } from '@/stores/paper'
import type { Section } from '@/types/paper'

const route = useRoute()
const store = usePaperStore()
const activeNames = ref<string[]>([])

const paper = computed(() => store.currentPaper)

const mainSections = computed(() => 
  paper.value?.sections.filter((s: Section) => s.level === 1) || []
)

const hasOutline = computed(() => 
  paper.value && paper.value.sections.length > 0
)

const isDraftDone = computed(() => 
  mainSections.value.every((s: Section) => s.is_draft_done)
)

// isRefineDone 已不再需要，因为已移除润色功能

const statusType = computed(() => {
  const map: Record<string, string> = {
    draft: 'info',
    generating: 'warning',
    completed: 'success',
    failed: 'danger',
  }
  return map[paper.value?.status || 'draft'] || 'info'
})

const statusText = computed(() => {
  const map: Record<string, string> = {
    draft: '草稿',
    generating: '生成中',
    completed: '已完成',
    failed: '失败',
  }
  return map[paper.value?.status || 'draft'] || '未知'
})

const taskStatus = computed(() => {
  if (store.currentTask?.status === 'completed') return 'success'
  if (store.currentTask?.status === 'failed') return 'exception'
  return undefined
})

const progressTagType = computed(() => {
  const task = store.currentTask
  if (!task) return 'info'
  if (task.status === 'completed') return 'success'
  if (task.status === 'failed') return 'danger'
  return 'warning'
})

const progressStepText = computed(() => {
  const task = store.currentTask
  if (!task) return ''
  const stepMap: Record<string, string> = {
    outline: '生成大纲',
    draft: '生成论文',
    figures: '生成图表',
  }
  return stepMap[task.task_type] || task.task_type
})

const progressFormat = (percentage: number) => {
  return `${percentage}%`
}

const formatTime = (time: string) => {
  const date = new Date(time)
  const year = date.getFullYear()
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  const hours = String(date.getHours()).padStart(2, '0')
  const minutes = String(date.getMinutes()).padStart(2, '0')
  const seconds = String(date.getSeconds()).padStart(2, '0')
  return `${year}/${month}/${day} ${hours}:${minutes}:${seconds}`
}

const elapsedTime = ref<string>('0秒')
let elapsedTimer: number | null = null

const updateElapsedTime = () => {
  if (store.currentTask?.started_at) {
    const elapsed = Math.floor((Date.now() - new Date(store.currentTask.started_at).getTime()) / 1000)
    const minutes = Math.floor(elapsed / 60)
    const seconds = elapsed % 60
    if (minutes > 0) {
      elapsedTime.value = `${minutes}分${seconds}秒`
    } else {
      elapsedTime.value = `${seconds}秒`
    }
  }
}

const startElapsedTimer = () => {
  if (elapsedTimer === null && store.generating) {
    updateElapsedTime()
    elapsedTimer = window.setInterval(updateElapsedTime, 1000)
  }
}

const stopElapsedTimer = () => {
  if (elapsedTimer !== null) {
    clearInterval(elapsedTimer)
    elapsedTimer = null
  }
}

const getElapsedTime = () => {
  return elapsedTime.value
}

const formatContent = (content: string) => {
  // 简单格式化：换行转换
  return content.replace(/\n/g, '<br>')
}

const handleGenerate = async (step: 'outline' | 'draft' | 'refine') => {
  try {
    await store.generate(step)
    ElMessage.success('生成完成')
  } catch (e) {
    ElMessage.error('生成失败')
  }
}

const handleExport = async (format: 'word' | 'latex') => {
  if (!paper.value) return
  
  try {
    // 使用 POST 方法发送导出请求
    const response = await fetch(`http://localhost:8000/api/papers/${paper.value.id}/export`, {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        format: format,
        include_figures: true
      })
    })
    
    if (!response.ok) {
      throw new Error('导出失败')
    }
    
    // 获取文件名
    const contentDisposition = response.headers.get('Content-Disposition')
    let filename = `${paper.value.title}.${format === 'word' ? 'docx' : 'tex'}`
    if (contentDisposition) {
      const filenameMatch = contentDisposition.match(/filename="?(.+?)"?$/)
      if (filenameMatch) {
        filename = filenameMatch[1]
      }
    }
    
    // 下载文件
    const blob = await response.blob()
    const url = window.URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    document.body.appendChild(a)
    a.click()
    document.body.removeChild(a)
    window.URL.revokeObjectURL(url)
    
    ElMessage.success(`${format === 'word' ? 'Word' : 'LaTeX'} 文件已导出`)
  } catch (error) {
    console.error('Export error:', error)
    ElMessage.error(`导出失败: ${error instanceof Error ? error.message : '未知错误'}`)
  }
}

// 监听生成状态变化
watch(() => store.generating, (newVal) => {
  if (newVal) {
    startElapsedTimer()
  } else {
    stopElapsedTimer()
  }
})

onUnmounted(() => {
  stopElapsedTimer()
})

onMounted(() => {
  const id = route.params.id as string
  // 如果有任务正在运行，启动计时器
  if (store.generating && store.currentTask?.started_at) {
    startElapsedTimer()
  }
  store.fetchPaper(id)
  // 连接 WebSocket 接收实时进度
  store.connectWebSocket(id)
})

onUnmounted(() => {
  // 断开 WebSocket
  store.disconnectWebSocket()
  store.reset()
})
</script>

<style scoped lang="scss">
.paper-detail {
  h2 {
    margin: 0;
  }
  
  .actions {
    display: flex;
    gap: 10px;
  }
  
  .section-title {
    display: flex;
    justify-content: space-between;
    align-items: center;
    width: 100%;
    padding-right: 20px;
    
    .section-status {
      display: flex;
      align-items: center;
      gap: 10px;
      
      .word-count {
        color: #909399;
        font-size: 12px;
      }
    }
  }
  
  .section-content {
    padding: 12px;
    line-height: 1.8;
    
    .no-content {
      color: #909399;
      text-align: center;
      padding: 20px;
    }
  }
  
  .progress-card {
    .card-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      
      .is-loading {
        margin-right: 8px;
        animation: rotating 1.5s linear infinite;
      }
    }
    
    .progress-info {
      margin-top: 16px;
      
      .progress-message {
        display: flex;
        align-items: center;
        gap: 8px;
        color: #606266;
        font-size: 14px;
        margin: 0;
        
        .el-icon {
          animation: rotating 1.5s linear infinite;
        }
      }
      
      .progress-time {
        color: #909399;
        font-size: 12px;
        margin: 8px 0 0 0;
      }
    }
  }
}

@keyframes rotating {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
</style>
