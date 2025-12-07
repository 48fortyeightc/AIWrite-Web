<template>
  <div class="paper-list">
    <div class="card">
      <div class="card-header">
        <span>论文列表</span>
        <el-button type="primary" @click="$router.push('/papers/new')">
          <el-icon><Plus /></el-icon>
          新建论文
        </el-button>
      </div>
      
      <el-table :data="store.papers" stripe v-loading="store.loading">
        <el-table-column prop="title" label="标题" min-width="200" />
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="statusType(row.status)">
              {{ statusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="进度" width="150">
          <template #default="{ row }">
            <el-progress 
              :percentage="getProgress(row)" 
              :status="row.status === 'completed' ? 'success' : undefined"
            />
          </template>
        </el-table-column>
        <el-table-column prop="word_count" label="字数" width="100">
          <template #default="{ row }">
            {{ row.word_count }} / {{ row.target_word_count }}
          </template>
        </el-table-column>
        <el-table-column prop="updated_at" label="更新时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.updated_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button text type="primary" @click="$router.push(`/papers/${row.id}`)">
              查看
            </el-button>
            <el-button text type="danger" @click="handleDelete(row.id)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </div>
  </div>
</template>

<script setup lang="ts">
import { onMounted } from 'vue'
import { Plus } from '@element-plus/icons-vue'
import { ElMessageBox, ElMessage } from 'element-plus'
import { usePaperStore } from '@/stores/paper'

const store = usePaperStore()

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

const getProgress = (paper: { status: string; word_count: number; target_word_count: number }) => {
  if (paper.status === 'completed') return 100
  if (paper.status === 'draft') return 0
  return Math.min(100, Math.round((paper.word_count / paper.target_word_count) * 100))
}

const formatDate = (date: string) => {
  return new Date(date).toLocaleString('zh-CN')
}

const handleDelete = async (id: string) => {
  try {
    await ElMessageBox.confirm('确定要删除这篇论文吗？', '确认删除', {
      type: 'warning',
    })
    await store.deletePaper(id)
    ElMessage.success('删除成功')
  } catch {
    // 用户取消
  }
}

onMounted(() => {
  store.fetchPapers()
})
</script>
