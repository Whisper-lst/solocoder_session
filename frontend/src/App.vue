<template>
  <el-config-provider :locale="zhCn">
    <div class="app-container">
      <el-container>
        <el-aside width="240px" class="sidebar">
          <div class="logo">
            <el-icon :size="32" color="#409EFF"><Monitor /></el-icon>
            <span class="logo-text">可观测性平台</span>
          </div>
          
          <el-menu
            :default-active="activeMenu"
            class="sidebar-menu"
            background-color="#304156"
            text-color="#bfcbd9"
            active-text-color="#409EFF"
            router
          >
            <el-menu-item index="/dashboard">
              <el-icon><Grid /></el-icon>
              <span>仪表盘</span>
            </el-menu-item>
            
            <el-menu-item index="/logs">
              <el-icon><Document /></el-icon>
              <span>日志</span>
            </el-menu-item>
            
            <el-menu-item index="/metrics">
              <el-icon><DataLine /></el-icon>
              <span>指标</span>
            </el-menu-item>
            
            <el-menu-item index="/traces">
              <el-icon><Share /></el-icon>
              <span>追踪</span>
            </el-menu-item>
            
            <el-sub-menu index="/alerts">
              <template #title>
                <el-icon><Bell /></el-icon>
                <span>警报</span>
              </template>
              <el-menu-item index="/alerts/rules">警报规则</el-menu-item>
              <el-menu-item index="/alerts/history">警报历史</el-menu-item>
            </el-sub-menu>
            
            <el-menu-item index="/queries">
              <el-icon><Search /></el-icon>
              <span>查询</span>
            </el-menu-item>
          </el-menu>
        </el-aside>
        
        <el-container>
          <el-header class="header">
            <div class="header-left">
              <el-breadcrumb separator="/">
                <el-breadcrumb-item :to="{ path: '/' }">首页</el-breadcrumb-item>
                <el-breadcrumb-item v-if="currentPageName">{{ currentPageName }}</el-breadcrumb-item>
              </el-breadcrumb>
            </div>
            
            <div class="header-right">
              <el-tooltip content="刷新数据" placement="bottom">
                <el-button type="text" @click="handleRefresh">
                  <el-icon :size="18"><Refresh /></el-icon>
                </el-button>
              </el-tooltip>
              
              <el-tooltip content="系统设置" placement="bottom">
                <el-button type="text">
                  <el-icon :size="18"><Setting /></el-icon>
                </el-button>
              </el-tooltip>
              
              <el-dropdown>
                <span class="user-info">
                  <el-avatar :size="32" icon="UserFilled" />
                  <span class="username">管理员</span>
                </span>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item>个人中心</el-dropdown-item>
                    <el-dropdown-item divided>退出登录</el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </el-header>
          
          <el-main class="main-content">
            <router-view />
          </el-main>
        </el-container>
      </el-container>
    </div>
  </el-config-provider>
</template>

<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import zhCn from 'element-plus/es/locale/lang/zh-cn'
import {
  Monitor, Grid, Document, DataLine, Share, Bell, Search,
  Refresh, Setting, UserFilled
} from '@element-plus/icons-vue'

const route = useRoute()

const activeMenu = computed(() => route.path)

const currentPageName = computed(() => {
  const nameMap: Record<string, string> = {
    '/dashboard': '仪表盘',
    '/logs': '日志',
    '/metrics': '指标',
    '/traces': '追踪',
    '/alerts/rules': '警报规则',
    '/alerts/history': '警报历史',
    '/queries': '查询'
  }
  return nameMap[route.path] || ''
})

const handleRefresh = () => {
  window.location.reload()
}
</script>

<style>
* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

html, body, #app {
  height: 100%;
  font-family: 'Helvetica Neue', Helvetica, 'PingFang SC', 'Hiragino Sans GB', 'Microsoft YaHei', '微软雅黑', Arial, sans-serif;
}

.app-container {
  height: 100%;
}

.sidebar {
  background-color: #304156;
  transition: width 0.3s;
}

.logo {
  height: 60px;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 0 16px;
  border-bottom: 1px solid #3a4a5b;
}

.logo-text {
  margin-left: 10px;
  font-size: 18px;
  font-weight: bold;
  color: #fff;
}

.sidebar-menu {
  border-right: none;
}

.header {
  background-color: #fff;
  box-shadow: 0 1px 4px rgba(0, 21, 41, 0.08);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
}

.header-left, .header-right {
  display: flex;
  align-items: center;
}

.user-info {
  display: flex;
  align-items: center;
  cursor: pointer;
  padding: 0 10px;
}

.username {
  margin-left: 8px;
  color: #606266;
}

.main-content {
  background-color: #f0f2f5;
  padding: 20px;
  min-height: calc(100vh - 60px);
}
</style>
