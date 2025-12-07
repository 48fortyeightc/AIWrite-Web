<template>
  <div class="home">
    <div class="welcome card">
      <h2>欢迎使用 AIWrite</h2>
      <p>AI 驱动的论文写作助手，帮助您快速生成高质量学术论文</p>
      
      <el-button type="primary" size="large" @click="$router.push('/papers/new')">
        <el-icon><Plus /></el-icon>
        开始写作
      </el-button>
    </div>
    
    <div class="stats">
      <el-row :gutter="20">
        <el-col :span="8">
          <div class="stat-card card">
            <div class="stat-icon">
              <el-icon :size="40" color="#409EFF"><Document /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ paperCount }}</div>
              <div class="stat-label">论文总数</div>
            </div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="stat-card card">
            <div class="stat-icon">
              <el-icon :size="40" color="#67C23A"><Finished /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ completedCount }}</div>
              <div class="stat-label">已完成</div>
            </div>
          </div>
        </el-col>
        <el-col :span="8">
          <div class="stat-card card">
            <div class="stat-icon">
              <el-icon :size="40" color="#E6A23C"><Loading /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ generatingCount }}</div>
              <div class="stat-label">生成中</div>
            </div>
          </div>
        </el-col>
      </el-row>
    </div>
    
    <div class="recent card" v-if="recentPapers.length">
      <div class="card-header">
        <span>最近论文</span>
        <el-button text @click="$router.push('/papers')">查看全部</el-button>
      </div>
      
      <el-table :data="recentPapers" stripe>
        <el-table-column prop="title" label="标题" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">
              {{ statusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="word_count" label="字数" width="100" />
        <el-table-column prop="updated_at" label="更新时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.updated_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button text type="primary" @click="$router.push(`/papers/${row.id}`)">
              查看
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { computed, onMounted } from 'vue'
import { Document, Plus, Finished, Loading } from '@element-plus/icons-vue'
import { usePaperStore } from '@/stores/paper'

const store = usePaperStore()

const paperCount = computed(() => store.papers.length)
const completedCount = computed(() => 
  store.papers.filter(p => p.status === 'completed').length
)
const generatingCount = computed(() => 
  store.papers.filter(p => p.status === 'generating').length
)
const recentPapers = computed(() => store.papers.slice(0, 5))

const statusType = (status: string) => {
  const map: Record<string, string> = {
    draft: 'info',
    generating: 'warning',
    completed: 'success',
    failed: 'danger',
  }
  return map[status] || 'info'
}

const statusText = (status: string) => {
  const map: Record<string, string> = {
    draft: '草稿',
    generating: '生成中',
    completed: '已完成',
    failed: '失败',
  }
  return map[status] || status
}

const formatDate = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

onMounted(() => {
  store.fetchPapers()
})
</script>

<style scoped lang="scss">
.home {
  .welcome {
    text-align: center;
    padding: 40px;
    
    h2 {
      margin-bottom: 16px;
    }
    
    p {
      color: #666;
      margin-bottom: 24px;
    }
  }
  
  .stat-card {
    display: flex;
    align-items: center;
    
    .stat-icon {
      margin-right: 20px;
    }
    
    .stat-value {
      font-size: 32px;
      font-weight: bold;
    }
    
    .stat-label {
      color: #666;
    }
  }
}
</style>
