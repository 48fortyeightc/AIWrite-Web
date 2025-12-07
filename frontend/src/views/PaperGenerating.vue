<template>
  <div class="paper-generating">
    <div class="card">
      <div class="card-header">
        <el-icon><Loading /></el-icon>
        <span>生成中...</span>
      </div>

      <!-- 基本信息 -->
      <div class="paper-info">
        <h2>{{ paperTitle }}</h2>
        <div class="info-meta">
          <el-tag>{{ paperTopic }}</el-tag>
          <span>目标字数: {{ targetWordCount }}</span>
        </div>
      </div>

      <!-- 进度条 -->
      <div class="progress-section">
        <el-progress 
          :percentage="progress" 
          :status="progressStatus"
          :stroke-width="20"
        />
        <div class="progress-text">{{ progressText }}</div>
        <div class="elapsed-time" v-if="startTime > 0">
          <el-icon><Clock /></el-icon>
          已用时间: {{ elapsedTime }}
        </div>
      </div>

      <!-- 步骤列表 -->
      <el-timeline class="steps-timeline">
        <el-timeline-item
          v-for="step in steps"
          :key="step.name"
          :type="getStepType(step.status)"
          :icon="getStepIcon(step.status)"
          :size="step.status === 'processing' ? 'large' : 'normal'"
        >
          <div class="step-item">
            <div class="step-header">
              <span class="step-name">{{ step.name }}</span>
              <el-tag :type="getStepTagType(step.status)" size="small">
                {{ getStepStatusText(step.status) }}
              </el-tag>
            </div>
            <div v-if="step.message" class="step-message">{{ step.message }}</div>
            
            <!-- 图片识别结果 -->
            <div v-if="step.name === '图片识别' && step.result" class="recognition-results">
              <el-divider content-position="left">识别结果</el-divider>
              <div class="result-grid">
                <div 
                  v-for="(result, index) in step.result" 
                  :key="index"
                  class="result-item"
                >
                  <el-image 
                    :src="result.thumbnail"
                    :preview-src-list="[result.original]"
                    fit="cover"
                    class="result-image"
                  />
                  <div class="result-info">
                    <el-tag size="small" :type="result.type === 'figure' ? 'primary' : 'success'">
                      {{ result.type === 'figure' ? '图片' : '表格' }}
                    </el-tag>
                    <p class="result-desc">{{ result.description }}</p>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </el-timeline-item>
      </el-timeline>

      <!-- 操作按钮 -->
      <div class="actions">
        <el-button @click="handleCancel" :disabled="isCompleted">
          取消生成
        </el-button>
        <el-button 
          type="primary" 
          @click="handleViewPaper" 
          v-if="isCompleted"
        >
          查看论文
        </el-button>
      </div>
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Loading, Check, Close, Clock } from '@element-plus/icons-vue'
import { cancelTask } from '@/api/paper'

const route = useRoute()
const router = useRouter()

const paperId = route.params.id as string
const paperTitle = ref('')
const paperTopic = ref('')
const targetWordCount = ref(0)

// WebSocket 连接
let ws: WebSocket | null = null

// 进度状态
const progress = ref(0)
const progressStatus = ref<'success' | 'warning' | 'exception' | ''>('')
const progressText = ref('正在连接...')
const startTime = ref<number>(0)
const elapsedTime = ref<string>('0秒')
let timerInterval: number | null = null

interface Step {
  name: string
  status: 'pending' | 'processing' | 'completed' | 'failed'
  message?: string
  result?: any
}

const steps = ref<Step[]>([
  { name: '初始化', status: 'pending' },
  { name: '图片识别', status: 'pending' },
  { name: '生成大纲', status: 'pending' },
  { name: '生成内容', status: 'pending' }
])

const isCompleted = computed(() => 
  steps.value.every(s => s.status === 'completed') || 
  steps.value.some(s => s.status === 'failed')
)

const updateElapsedTime = () => {
  if (startTime.value > 0) {
    const elapsed = Math.floor((Date.now() - startTime.value) / 1000)
    const minutes = Math.floor(elapsed / 60)
    const seconds = elapsed % 60
    if (minutes > 0) {
      elapsedTime.value = `${minutes}分${seconds}秒`
    } else {
      elapsedTime.value = `${seconds}秒`
    }
  }
}

const startTimer = () => {
  if (!startTime.value) {
    startTime.value = Date.now()
  }
  if (timerInterval === null) {
    timerInterval = window.setInterval(updateElapsedTime, 1000)
  }
}

const stopTimer = () => {
  if (timerInterval !== null) {
    clearInterval(timerInterval)
    timerInterval = null
  }
}

const connectWebSocket = () => {
  const wsUrl = `ws://localhost:8000/api/ws/papers/${paperId}`
  ws = new WebSocket(wsUrl)

  ws.onopen = () => {
    console.log('WebSocket 连接成功')
    progressText.value = '已连接，等待生成任务...'
  }

  ws.onmessage = (event) => {
    try {
      const data = JSON.parse(event.data)
      handleProgressUpdate(data)
    } catch (error) {
      console.error('解析 WebSocket 消息失败:', error)
    }
  }

  ws.onerror = (error) => {
    console.error('WebSocket 错误:', error)
    ElMessage.error('连接失败，请刷新页面重试')
    progressStatus.value = 'exception'
  }

  ws.onclose = () => {
    console.log('WebSocket 连接关闭')
  }
}

// 步骤映射：后端 step 值 -> 前端步骤名称
const stepMapping: Record<string, string> = {
  'outline': '生成大纲',
  'draft': '生成内容',
  'refine': '生成内容',
  'init': '初始化'
}

const handleProgressUpdate = (data: any) => {
  console.log('收到进度更新:', data)

  // 更新论文信息
  if (data.paper_info) {
    paperTitle.value = data.paper_info.title
    paperTopic.value = data.paper_info.topic
    targetWordCount.value = data.paper_info.target_word_count
  }

  // 更新进度
  if (data.progress !== undefined) {
    progress.value = data.progress
    // 如果进度大于0且计时器未启动，启动计时器
    if (data.progress > 0 && startTime.value === 0) {
      startTimer()
    }
  }

  // 更新进度文本
  if (data.message) {
    progressText.value = data.message
  }

  // 更新步骤状态
  if (data.step) {
    // 将后端的 step 映射到前端步骤名称
    const frontendStepName = stepMapping[data.step] || data.step
    const stepIndex = steps.value.findIndex(s => s.name === frontendStepName)
    
    if (stepIndex !== -1) {
      // 根据进度百分比判断状态
      let stepStatus: Step['status'] = 'processing'
      if (data.status === 'completed' || data.progress === 100) {
        stepStatus = 'completed'
      } else if (data.status === 'failed') {
        stepStatus = 'failed'
      }
      
      steps.value[stepIndex].status = stepStatus
      steps.value[stepIndex].message = data.message
      
      // 如果当前步骤正在进行，标记之前的步骤为完成
      if (stepStatus === 'processing') {
        for (let i = 0; i < stepIndex; i++) {
          if (steps.value[i].status === 'pending') {
            steps.value[i].status = 'completed'
          }
        }
      }
      
      // 如果是图片识别步骤，保存识别结果
      if (frontendStepName === '图片识别' && data.result) {
        steps.value[stepIndex].result = data.result
      }
    }
    
    // 特殊处理：大纲生成的不同阶段也要更新图片识别步骤
    if (data.step === 'outline' && data.message) {
      if (data.message.includes('图片') || data.message.includes('识别')) {
        const visionStepIndex = steps.value.findIndex(s => s.name === '图片识别')
        if (visionStepIndex !== -1 && steps.value[visionStepIndex].status === 'pending') {
          steps.value[visionStepIndex].status = 'processing'
          steps.value[visionStepIndex].message = data.message
        }
      }
    }
  }

  // 更新进度条状态
  if (data.status === 'completed') {
    progressStatus.value = 'success'
    stopTimer()
    // 标记所有步骤为完成
    steps.value.forEach(step => {
      if (step.status !== 'failed') {
        step.status = 'completed'
      }
    })
    ElMessage.success('论文生成完成！')
  } else if (data.status === 'failed') {
    progressStatus.value = 'exception'
    stopTimer()
    ElMessage.error('生成失败: ' + data.message)
  }
}

const handleCancel = async () => {
  try {
    await ElMessageBox.confirm(
      '确定要取消生成任务吗？已生成的内容将会保留。',
      '取消确认',
      {
        confirmButtonText: '确定',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )

    // TODO: 从任务 ID 取消任务
    // await cancelTask(taskId)
    
    ElMessage.success('已取消生成任务')
    router.push('/papers')
  } catch (error) {
    // 用户取消确认
  }
}

const handleViewPaper = () => {
  router.push(`/papers/${paperId}`)
}

const getStepType = (status: Step['status']) => {
  switch (status) {
    case 'completed': return 'success'
    case 'processing': return 'primary'
    case 'failed': return 'danger'
    default: return 'info'
  }
}

const getStepIcon = (status: Step['status']) => {
  switch (status) {
    case 'completed': return Check
    case 'processing': return Loading
    case 'failed': return Close
    default: return Clock
  }
}

const getStepTagType = (status: Step['status']) => {
  switch (status) {
    case 'completed': return 'success'
    case 'processing': return 'primary'
    case 'failed': return 'danger'
    default: return 'info'
  }
}

const getStepStatusText = (status: Step['status']) => {
  switch (status) {
    case 'completed': return '已完成'
    case 'processing': return '进行中'
    case 'failed': return '失败'
    default: return '等待中'
  }
}

onMounted(() => {
  connectWebSocket()
})

onUnmounted(() => {
  if (ws) {
    ws.close()
  }
  stopTimer()
})
</script>

<style scoped lang="scss">
.paper-generating {
  max-width: 1000px;
  margin: 0 auto;
  padding: 20px;

  .card {
    background: white;
    border-radius: 8px;
    padding: 24px;
    box-shadow: 0 2px 12px 0 rgba(0, 0, 0, 0.1);

    .card-header {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-bottom: 24px;
      font-size: 18px;
      font-weight: 600;
      color: #303133;

      .el-icon {
        animation: rotate 1s linear infinite;
      }
    }
  }

  .paper-info {
    margin-bottom: 32px;

    h2 {
      margin: 0 0 12px 0;
      font-size: 24px;
      color: #303133;
    }

    .info-meta {
      display: flex;
      align-items: center;
      gap: 16px;
      font-size: 14px;
      color: #606266;
    }
  }

  .progress-section {
    margin-bottom: 32px;

    .progress-text {
      margin-top: 12px;
      text-align: center;
      font-size: 14px;
      color: #606266;
    }

    .elapsed-time {
      margin-top: 8px;
      text-align: center;
      font-size: 14px;
      color: #409eff;
      display: flex;
      align-items: center;
      justify-content: center;
      gap: 4px;
      font-weight: 500;
    }
  }

  .steps-timeline {
    margin: 32px 0;
    padding: 0 12px;

    .step-item {
      .step-header {
        display: flex;
        align-items: center;
        gap: 12px;
        margin-bottom: 8px;

        .step-name {
          font-size: 16px;
          font-weight: 500;
          color: #303133;
        }
      }

      .step-message {
        margin-top: 8px;
        font-size: 14px;
        color: #909399;
      }

      .recognition-results {
        margin-top: 16px;

        .result-grid {
          display: grid;
          grid-template-columns: repeat(auto-fill, minmax(200px, 1fr));
          gap: 16px;
        }

        .result-item {
          border: 1px solid #dcdfe6;
          border-radius: 4px;
          padding: 12px;
          transition: all 0.3s;

          &:hover {
            box-shadow: 0 2px 8px rgba(0, 0, 0, 0.1);
          }

          .result-image {
            width: 100%;
            height: 120px;
            border-radius: 4px;
            margin-bottom: 8px;
          }

          .result-info {
            .result-desc {
              margin: 8px 0 0 0;
              font-size: 12px;
              color: #606266;
              line-height: 1.5;
              display: -webkit-box;
              -webkit-line-clamp: 2;
              -webkit-box-orient: vertical;
              overflow: hidden;
            }
          }
        }
      }
    }
  }

  .actions {
    display: flex;
    justify-content: center;
    gap: 12px;
    margin-top: 32px;
    padding-top: 24px;
    border-top: 1px solid #ebeef5;
  }
}

@keyframes rotate {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}
</style>
