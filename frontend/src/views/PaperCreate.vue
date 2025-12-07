<template>
  <div class="paper-create">
    <div class="card">
      <div class="card-header">
        <el-button text @click="$router.back()">
          <el-icon><ArrowLeft /></el-icon>
          返回
        </el-button>
        <span>创建新论文</span>
      </div>

      <el-form
        ref="formRef"
        :model="form"
        :rules="rules"
        label-width="120px"
        class="paper-form"
      >
        <el-form-item label="论文标题" prop="title">
          <el-input
            v-model="form.title"
            placeholder="请输入论文标题"
            clearable
          />
        </el-form-item>

        <el-form-item label="研究主题" prop="topic">
          <el-input
            v-model="form.topic"
            type="textarea"
            :rows="3"
            placeholder="请详细描述论文的研究主题、研究目的和主要内容"
          />
        </el-form-item>

        <el-form-item label="关键词" prop="keywords">
          <el-input
            v-model="form.keywords"
            placeholder="多个关键词用逗号分隔"
            clearable
          />
        </el-form-item>

        <el-form-item label="目标字数" prop="target_word_count">
          <el-input-number
            v-model="form.target_word_count"
            :min="1000"
            :max="50000"
            :step="1000"
          />
        </el-form-item>

        <el-form-item label="语言" prop="language">
          <el-radio-group v-model="form.language">
            <el-radio value="zh">中文</el-radio>
            <el-radio value="en">英文</el-radio>
          </el-radio-group>
        </el-form-item>

        <el-divider content-position="left">上传图片</el-divider>

        <el-form-item label="论文图片">
          <el-upload
            v-model:file-list="imageFiles"
            :auto-upload="false"
            list-type="picture-card"
            accept="image/*"
            multiple
            :on-preview="handlePreview"
            :on-remove="handleRemoveImage"
          >
            <el-icon><Plus /></el-icon>
            <template #tip>
              <div class="el-upload__tip">
                上传论文中需要使用的图片（支持 jpg/png/gif 格式）<br />
                AI 将自动识别图片内容并在生成大纲时分配到合适的章节
              </div>
            </template>
          </el-upload>
        </el-form-item>

        <el-divider content-position="left">上传表格数据</el-divider>

        <el-form-item label="Excel 文件">
          <el-upload
            v-model:file-list="tableFiles"
            :auto-upload="false"
            accept=".xlsx,.xls,.csv"
            multiple
            :on-remove="handleRemoveTable"
          >
            <el-button>
              <el-icon><Upload /></el-icon>
              选择文件
            </el-button>
            <template #tip>
              <div class="el-upload__tip">
                上传 Excel 或 CSV 文件（可选）<br />
                AI 将根据文件内容生成表格
              </div>
            </template>
          </el-upload>
        </el-form-item>

        <el-form-item>
          <el-button type="primary" @click="handleSubmit" :loading="loading">
            <el-icon><Check /></el-icon>
            创建论文并生成大纲
          </el-button>
          <el-button @click="$router.back()">取消</el-button>
        </el-form-item>
      </el-form>
    </div>

    <!-- 图片预览对话框 -->
    <el-dialog v-model="previewVisible" title="图片预览">
      <img :src="previewUrl" class="preview-image" />
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, type FormInstance, type FormRules, type UploadUserFile } from 'element-plus'
import { ArrowLeft, Plus, Upload, Check } from '@element-plus/icons-vue'
import { createPaperWithFiles, generatePaper } from '@/api/paper'

const router = useRouter()
const formRef = ref<FormInstance>()
const loading = ref(false)

// 表单数据
const form = reactive({
  title: '',
  topic: '',
  keywords: '',
  target_word_count: 8000,
  language: 'zh'
})

// 图片文件列表
const imageFiles = ref<UploadUserFile[]>([])

// 表格文件列表
const tableFiles = ref<UploadUserFile[]>([])

// 图片预览
const previewVisible = ref(false)
const previewUrl = ref('')

// 表单验证规则
const rules: FormRules = {
  title: [
    { required: true, message: '请输入论文标题', trigger: 'blur' },
    { min: 5, max: 200, message: '标题长度在 5 到 200 个字符', trigger: 'blur' }
  ],
  topic: [
    { required: true, message: '请输入研究主题', trigger: 'blur' },
    { min: 20, max: 2000, message: '主题描述长度在 20 到 2000 个字符', trigger: 'blur' }
  ],
  target_word_count: [
    { required: true, message: '请设置目标字数', trigger: 'blur' }
  ]
}

// 预览图片
const handlePreview = (file: UploadUserFile) => {
  previewUrl.value = file.url || ''
  previewVisible.value = true
}

// 移除图片
const handleRemoveImage = (file: UploadUserFile) => {
  const index = imageFiles.value.indexOf(file)
  if (index > -1) {
    imageFiles.value.splice(index, 1)
  }
}

// 移除表格
const handleRemoveTable = (file: UploadUserFile) => {
  const index = tableFiles.value.indexOf(file)
  if (index > -1) {
    tableFiles.value.splice(index, 1)
  }
}

// 提交表单
const handleSubmit = async () => {
  console.log('=== handleSubmit 被调用 ===')
  if (!formRef.value) {
    console.log('formRef 不存在')
    return
  }

  await formRef.value.validate(async (valid) => {
    console.log('表单验证结果:', valid)
    if (!valid) return

    loading.value = true
    console.log('开始提交...')

    try {
      // 创建 FormData
      const formData = new FormData()
      formData.append('title', form.title)
      formData.append('topic', form.topic)
      formData.append('target_word_count', String(form.target_word_count))
      formData.append('language', form.language)
      
      if (form.keywords) {
        formData.append('keywords', form.keywords)
      }

      // 添加图片文件
      imageFiles.value.forEach((file) => {
        if (file.raw) {
          formData.append('images', file.raw)
        }
      })

      // 添加表格文件
      tableFiles.value.forEach((file) => {
        if (file.raw) {
          formData.append('tables', file.raw)
        }
      })

      console.log('FormData 准备完成，开始调用 API...')
      console.log('表单数据:', {
        title: form.title,
        topic: form.topic,
        keywords: form.keywords,
        target_word_count: form.target_word_count,
        language: form.language,
        imageCount: imageFiles.value.length,
        tableCount: tableFiles.value.length
      })

      // 创建论文
      const paper = await createPaperWithFiles(formData)
      console.log('API 调用成功，论文 ID:', paper.id)
      
      ElMessage.success('论文创建成功，开始生成大纲...')

      // 触发大纲生成
      await generatePaper(paper.id, { step: 'outline' })

      // 跳转到生成进度页面
      router.push(`/papers/${paper.id}/generating`)
    } catch (error: any) {
      console.error('创建论文失败:', error)
      ElMessage.error(error.message || '创建论文失败')
    } finally {
      loading.value = false
    }
  })
}
</script>

<style scoped lang="scss">
.paper-create {
  max-width: 900px;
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
    }
  }

  .paper-form {
    margin-top: 24px;

    :deep(.el-upload__tip) {
      margin-top: 8px;
      font-size: 12px;
      color: #909399;
      line-height: 1.5;
    }
  }

  .preview-image {
    width: 100%;
    display: block;
  }
}
</style>
