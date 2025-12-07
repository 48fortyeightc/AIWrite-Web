<template>
  <div class="mermaid-viewer">
    <div class="viewer-toolbar">
      <el-button-group>
        <el-button :icon="ZoomIn" @click="handleZoom(1.2)">放大</el-button>
        <el-button :icon="ZoomOut" @click="handleZoom(0.8)">缩小</el-button>
        <el-button :icon="RefreshRight" @click="handleReset">重置</el-button>
      </el-button-group>
      <el-button :icon="Download" @click="handleDownload">下载图片</el-button>
    </div>

    <div class="viewer-container" ref="containerRef">
      <div 
        v-if="!error"
        ref="mermaidRef" 
        class="mermaid-content"
        :style="{ transform: `scale(${scale})` }"
        v-html="renderedSvg"
      />
      <el-alert
        v-else
        type="error"
        :title="error"
        :closable="false"
        show-icon
      />
    </div>
  </div>
</template>

<script setup lang="ts">
import { ref, watch, onMounted, nextTick } from 'vue'
import { ElMessage } from 'element-plus'
import { ZoomIn, ZoomOut, RefreshRight, Download } from '@element-plus/icons-vue'
import mermaid from 'mermaid'

interface Props {
  code: string
  theme?: 'default' | 'dark' | 'forest' | 'neutral'
}

const props = withDefaults(defineProps<Props>(), {
  theme: 'default'
})

const mermaidRef = ref<HTMLElement>()
const containerRef = ref<HTMLElement>()
const renderedSvg = ref('')
const error = ref('')
const scale = ref(1)

// 初始化 Mermaid
onMounted(() => {
  mermaid.initialize({
    startOnLoad: false,
    theme: props.theme,
    securityLevel: 'loose',
    fontFamily: 'Arial, sans-serif'
  })
  renderDiagram()
})

// 监听代码变化
watch(() => props.code, () => {
  renderDiagram()
})

// 监听主题变化
watch(() => props.theme, (newTheme) => {
  mermaid.initialize({ theme: newTheme })
  renderDiagram()
})

const renderDiagram = async () => {
  if (!props.code) {
    error.value = '无内容'
    return
  }

  try {
    error.value = ''
    
    // 生成唯一 ID
    const id = `mermaid-${Date.now()}`
    
    // 渲染图表
    const { svg } = await mermaid.render(id, props.code)
    renderedSvg.value = svg
    
    await nextTick()
    
    // 添加样式使 SVG 适应容器
    if (mermaidRef.value) {
      const svgElement = mermaidRef.value.querySelector('svg')
      if (svgElement) {
        svgElement.style.maxWidth = '100%'
        svgElement.style.height = 'auto'
      }
    }
  } catch (err: any) {
    console.error('Mermaid 渲染错误:', err)
    error.value = `渲染失败: ${err.message || '未知错误'}`
    ElMessage.error('Mermaid 图表渲染失败')
  }
}

const handleZoom = (factor: number) => {
  scale.value *= factor
  scale.value = Math.max(0.1, Math.min(scale.value, 3))
}

const handleReset = () => {
  scale.value = 1
}

const handleDownload = () => {
  if (!mermaidRef.value) return

  const svgElement = mermaidRef.value.querySelector('svg')
  if (!svgElement) {
    ElMessage.warning('没有可下载的图表')
    return
  }

  try {
    // 创建 canvas
    const canvas = document.createElement('canvas')
    const ctx = canvas.getContext('2d')
    if (!ctx) return

    // 获取 SVG 尺寸
    const bbox = svgElement.getBBox()
    canvas.width = bbox.width
    canvas.height = bbox.height

    // 转换 SVG 为图片
    const svgString = new XMLSerializer().serializeToString(svgElement)
    const svgBlob = new Blob([svgString], { type: 'image/svg+xml;charset=utf-8' })
    const url = URL.createObjectURL(svgBlob)

    const img = new Image()
    img.onload = () => {
      ctx.drawImage(img, 0, 0)
      
      // 下载
      canvas.toBlob((blob) => {
        if (!blob) return
        const downloadUrl = URL.createObjectURL(blob)
        const link = document.createElement('a')
        link.href = downloadUrl
        link.download = `mermaid-diagram-${Date.now()}.png`
        link.click()
        URL.revokeObjectURL(downloadUrl)
        URL.revokeObjectURL(url)
        ElMessage.success('下载成功')
      })
    }
    img.src = url
  } catch (err) {
    console.error('下载失败:', err)
    ElMessage.error('下载失败')
  }
}

// 暴露方法给父组件
defineExpose({
  renderDiagram,
  reset: handleReset
})
</script>

<style scoped lang="scss">
.mermaid-viewer {
  display: flex;
  flex-direction: column;
  height: 100%;
  border: 1px solid #dcdfe6;
  border-radius: 4px;
  background: #fff;

  .viewer-toolbar {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 12px;
    border-bottom: 1px solid #ebeef5;
    background: #f5f7fa;
  }

  .viewer-container {
    flex: 1;
    overflow: auto;
    padding: 20px;
    display: flex;
    justify-content: center;
    align-items: center;

    .mermaid-content {
      transition: transform 0.3s ease;
      transform-origin: center center;

      :deep(svg) {
        display: block;
        max-width: 100%;
        height: auto;
      }
    }
  }
}
</style>
