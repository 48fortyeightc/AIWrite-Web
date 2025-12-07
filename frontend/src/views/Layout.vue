<template>
  <div class="layout">
    <aside class="sidebar">
      <div class="logo">
        <h1>AIWrite</h1>
      </div>
      <el-menu
        :default-active="activeMenu"
        background-color="#304156"
        text-color="#bfcbd9"
        active-text-color="#409EFF"
        router
      >
        <el-menu-item index="/">
          <el-icon><House /></el-icon>
          <span>首页</span>
        </el-menu-item>
        <el-menu-item index="/papers">
          <el-icon><Document /></el-icon>
          <span>论文列表</span>
        </el-menu-item>
        <el-menu-item index="/papers/new">
          <el-icon><Plus /></el-icon>
          <span>新建论文</span>
        </el-menu-item>
      </el-menu>
    </aside>
    
    <main class="main">
      <header class="header">
        <el-breadcrumb separator="/">
          <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
          <el-breadcrumb-item v-if="route.meta.title">
            {{ route.meta.title }}
          </el-breadcrumb-item>
        </el-breadcrumb>
      </header>
      
      <section class="content">
        <router-view />
      </section>
    </main>
  </div>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import { House, Document, Plus } from '@element-plus/icons-vue'

const route = useRoute()
const activeMenu = computed(() => route.path)
</script>

<style scoped lang="scss">
.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  
  h1 {
    color: #fff;
    font-size: 20px;
    margin: 0;
  }
}

.el-menu {
  border-right: none;
}
</style>
