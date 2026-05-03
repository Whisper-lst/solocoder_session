<template>
  <el-config-provider :locale="zhCn">
    <el-container class="app-container">
      <el-aside width="240px" class="sidebar">
        <div class="logo">
          <el-icon size="32"><Monitor /></el-icon>
          <span class="title">MonitorHub</span>
        </div>
        <el-menu
          :default-active="activeMenu"
          router
          background-color="#1e1e2e"
          text-color="#cdd6f4"
          active-text-color="#89b4fa"
        >
          <el-menu-item index="/">
            <el-icon><Dashboard /></el-icon>
            <span>概览</span>
          </el-menu-item>
          
          <el-sub-menu index="services">
            <template #title>
              <el-icon><OfficeBuilding /></el-icon>
              <span>服务管理</span>
            </template>
            <el-menu-item index="/services">服务列表</el-menu-item>
            <el-menu-item index="/services/add">添加服务</el-menu-item>
          </el-sub-menu>
          
          <el-sub-menu index="monitoring">
            <template #title>
              <el-icon><TrendCharts /></el-icon>
              <span>监控指标</span>
            </template>
            <el-menu-item index="/metrics">指标概览</el-menu-item>
            <el-menu-item index="/logs">日志聚合</el-menu-item>
            <el-menu-item index="/traces">链路追踪</el-menu-item>
          </el-sub-menu>
          
          <el-menu-item index="/dashboards">
            <el-icon><Grid /></el-icon>
            <span>仪表盘</span>
          </el-menu-item>
          
          <el-menu-item index="/alerts">
            <el-icon><Bell /></el-icon>
            <span>警报管理</span>
            <el-badge 
              :value="activeAlertCount" 
              :max="99" 
              class="alert-badge"
              v-if="activeAlertCount > 0"
            />
          </el-menu-item>
          
          <el-sub-menu index="synthetic">
            <template #title>
              <el-icon><Connection /></el-icon>
              <span>综合监控</span>
            </template>
            <el-menu-item index="/synthetic">检查配置</el-menu-item>
            <el-menu-item index="/synthetic/results">检查结果</el-menu-item>
          </el-sub-menu>
        </el-menu>
      </el-aside>
      
      <el-container>
        <el-header class="header">
          <div class="header-title">
            <span>{{ pageTitle }}</span>
          </div>
          <div class="header-actions">
            <el-tooltip content="刷新数据" placement="bottom">
              <el-button icon="Refresh" circle @click="handleRefresh" />
            </el-tooltip>
            <el-tooltip content="系统设置" placement="bottom">
              <el-button icon="Setting" circle />
            </el-tooltip>
          </div>
        </el-header>
        
        <el-main class="main-content">
          <router-view v-slot="{ Component }">
            <transition name="fade" mode="out-in">
              <component :is="Component" />
            </transition>
          </router-view>
        </el-main>
      </el-container>
    </el-container>
  </el-config-provider>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { useRoute } from 'vue-router'
import zhCn from 'element-plus/dist/locale/zh-cn.mjs'

const route = useRoute()
const activeAlertCount = ref(0)

const activeMenu = computed(() => route.path)

const pageTitle = computed(() => {
  const titles = {
    '/': '概览',
    '/services': '服务管理',
    '/services/add': '添加服务',
    '/metrics': '指标概览',
    '/logs': '日志聚合',
    '/traces': '链路追踪',
    '/dashboards': '仪表盘',
    '/alerts': '警报管理',
    '/synthetic': '综合监控',
    '/synthetic/results': '检查结果'
  }
  return titles[route.path] || 'MonitorHub'
})

const handleRefresh = () => {
  window.location.reload()
}

watch(
  () => route.path,
  () => {
    window.scrollTo(0, 0)
  }
)
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body {
  height: 100%;
  font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
  background-color: #f5f5f5;
}

#app {
  height: 100%;
}

.app-container {
  height: 100%;
}

.sidebar {
  background-color: #1e1e2e;
  border-right: 1px solid #313244;
}

.logo {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 20px;
  color: #89b4fa;
  border-bottom: 1px solid #313244;
  margin-bottom: 10px;
}

.logo .title {
  font-size: 20px;
  font-weight: 600;
}

.el-menu {
  border-right: none;
}

.header {
  background-color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 24px;
  border-bottom: 1px solid #e4e4e7;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
}

.header-title {
  font-size: 18px;
  font-weight: 600;
  color: #18181b;
}

.header-actions {
  display: flex;
  gap: 12px;
}

.main-content {
  background-color: #fafafa;
  padding: 24px;
}

.alert-badge {
  margin-left: 8px;
}

.fade-enter-active,
.fade-leave-active {
  transition: opacity 0.2s ease;
}

.fade-enter-from,
.fade-leave-to {
  opacity: 0;
}

.card {
  background: #ffffff;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.05);
  padding: 20px;
}

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(240px, 1fr));
  gap: 20px;
  margin-bottom: 24px;
}

.stat-card {
  background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
  border-radius: 12px;
  padding: 24px;
  color: white;
}

.stat-card.up {
  background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
}

.stat-card.warning {
  background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
}

.stat-card.danger {
  background: linear-gradient(135deg, #eb3349 0%, #f45c43 100%);
}

.stat-card.info {
  background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
}

.stat-value {
  font-size: 32px;
  font-weight: 700;
  margin-bottom: 8px;
}

.stat-label {
  font-size: 14px;
  opacity: 0.9;
}

.chart-container {
  position: relative;
  height: 300px;
  width: 100%;
}

.status-badge {
  padding: 4px 12px;
  border-radius: 20px;
  font-size: 12px;
  font-weight: 500;
}

.status-up {
  background-color: #d1fae5;
  color: #065f46;
}

.status-down {
  background-color: #fee2e2;
  color: #991b1b;
}

.status-degraded {
  background-color: #fef3c7;
  color: #92400e;
}

.status-maintenance {
  background-color: #e0e7ff;
  color: #3730a3;
}

.search-bar {
  margin-bottom: 20px;
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}

.search-bar .el-input {
  width: 300px;
}

.table-actions {
  display: flex;
  gap: 8px;
}
</style>
