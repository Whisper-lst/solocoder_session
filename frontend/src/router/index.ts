import { createRouter, createWebHistory, RouteRecordRaw } from 'vue-router'

const routes: Array<RouteRecordRaw> = [
  {
    path: '/',
    redirect: '/dashboard'
  },
  {
    path: '/dashboard',
    name: 'Dashboard',
    component: () => import('@/views/Dashboard.vue'),
    meta: { title: '仪表盘' }
  },
  {
    path: '/logs',
    name: 'Logs',
    component: () => import('@/views/Logs.vue'),
    meta: { title: '日志' }
  },
  {
    path: '/metrics',
    name: 'Metrics',
    component: () => import('@/views/Metrics.vue'),
    meta: { title: '指标' }
  },
  {
    path: '/traces',
    name: 'Traces',
    component: () => import('@/views/Traces.vue'),
    meta: { title: '追踪' }
  },
  {
    path: '/alerts',
    redirect: '/alerts/rules'
  },
  {
    path: '/alerts/rules',
    name: 'AlertRules',
    component: () => import('@/views/AlertRules.vue'),
    meta: { title: '警报规则' }
  },
  {
    path: '/alerts/history',
    name: 'AlertHistory',
    component: () => import('@/views/AlertHistory.vue'),
    meta: { title: '警报历史' }
  },
  {
    path: '/queries',
    name: 'Queries',
    component: () => import('@/views/Queries.vue'),
    meta: { title: '查询' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, _from, next) => {
  document.title = `${to.meta.title || '可观测性平台'} - 全栈可观测性平台`
  next()
})

export default router
