import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/',
    name: 'Overview',
    component: () => import('@/views/Overview.vue'),
    meta: { title: '概览' }
  },
  {
    path: '/services',
    name: 'Services',
    component: () => import('@/views/Services.vue'),
    meta: { title: '服务管理' }
  },
  {
    path: '/services/add',
    name: 'ServiceAdd',
    component: () => import('@/views/ServiceForm.vue'),
    meta: { title: '添加服务' }
  },
  {
    path: '/services/:id',
    name: 'ServiceDetail',
    component: () => import('@/views/ServiceDetail.vue'),
    meta: { title: '服务详情' }
  },
  {
    path: '/metrics',
    name: 'Metrics',
    component: () => import('@/views/Metrics.vue'),
    meta: { title: '指标概览' }
  },
  {
    path: '/logs',
    name: 'Logs',
    component: () => import('@/views/Logs.vue'),
    meta: { title: '日志聚合' }
  },
  {
    path: '/traces',
    name: 'Traces',
    component: () => import('@/views/Traces.vue'),
    meta: { title: '链路追踪' }
  },
  {
    path: '/dashboards',
    name: 'Dashboards',
    component: () => import('@/views/Dashboards.vue'),
    meta: { title: '仪表盘' }
  },
  {
    path: '/dashboards/:id',
    name: 'DashboardDetail',
    component: () => import('@/views/DashboardDetail.vue'),
    meta: { title: '仪表盘详情' }
  },
  {
    path: '/alerts',
    name: 'Alerts',
    component: () => import('@/views/Alerts.vue'),
    meta: { title: '警报管理' }
  },
  {
    path: '/synthetic',
    name: 'Synthetic',
    component: () => import('@/views/Synthetic.vue'),
    meta: { title: '综合监控' }
  },
  {
    path: '/synthetic/results',
    name: 'SyntheticResults',
    component: () => import('@/views/SyntheticResults.vue'),
    meta: { title: '检查结果' }
  }
]

const router = createRouter({
  history: createWebHistory(),
  routes
})

router.beforeEach((to, from, next) => {
  document.title = `${to.meta.title || 'MonitorHub'} - 监控中心`
  next()
})

export default router
