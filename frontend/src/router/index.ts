import { createRouter, createWebHistory } from 'vue-router'
import type { RouteRecordRaw } from 'vue-router'

const routes: RouteRecordRaw[] = [
  {
    path: '/',
    component: () => import('@/views/Layout.vue'),
    children: [
      {
        path: '',
        name: 'home',
        component: () => import('@/views/Home.vue'),
        meta: { title: '首页' },
      },
      {
        path: 'papers',
        name: 'papers',
        component: () => import('@/views/PaperList.vue'),
        meta: { title: '论文列表' },
      },
      {
        path: 'papers/new',
        name: 'paper-new',
        component: () => import('@/views/PaperCreate.vue'),
        meta: { title: '新建论文' },
      },
      {
        path: 'papers/:id',
        name: 'paper-detail',
        component: () => import('@/views/PaperDetail.vue'),
        meta: { title: '论文详情' },
      },
      {
        path: 'papers/:id/generating',
        name: 'paper-generating',
        component: () => import('@/views/PaperGenerating.vue'),
        meta: { title: '生成中' },
      },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to, _from, next) => {
  document.title = `${to.meta.title || 'AIWrite'} - AI 论文写作助手`
  next()
})

export default router
