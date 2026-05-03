<template>
  <div class="logs-page">
    <div class="search-bar">
      <el-select 
        v-model="filterService" 
        placeholder="选择服务" 
        clearable 
        style="width: 180px;"
      >
        <el-option 
          v-for="service in services" 
          :key="service.id" 
          :label="service.name" 
          :value="service.id" 
        />
      </el-select>
      
      <el-select 
        v-model="filterLevel" 
        placeholder="日志级别" 
        clearable 
        multiple
        style="width: 220px;"
      >
        <el-option label="DEBUG" value="DEBUG" />
        <el-option label="INFO" value="INFO" />
        <el-option label="WARN" value="WARN" />
        <el-option label="ERROR" value="ERROR" />
        <el-option label="FATAL" value="FATAL" />
      </el-select>
      
      <el-input 
        v-model="searchTerm" 
        placeholder="搜索日志内容..." 
        clearable 
        style="width: 300px;"
        @keyup.enter="loadLogs"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
      
      <el-date-picker
        v-model="timeRange"
        type="datetimerange"
        range-separator="至"
        start-placeholder="开始时间"
        end-placeholder="结束时间"
        style="width: 350px;"
      />
      
      <el-button type="primary" @click="loadLogs">
        <el-icon><Search /></el-icon>
        查询
      </el-button>
      
      <el-button @click="loadLogs">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <el-row :gutter="24" style="margin-bottom: 24px;">
      <el-col :span="4" v-for="(count, level) in levelCounts" :key="level">
        <div 
          class="card" 
          style="text-align: center; cursor: pointer;"
          @click="toggleLevelFilter(level)"
        >
          <el-tag :type="getLevelTagType(level)" size="large">
            {{ level }}
          </el-tag>
          <div style="font-size: 24px; font-weight: 700; margin-top: 8px;">
            {{ count }}
          </div>
        </div>
      </el-col>
    </el-row>

    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="font-weight: 600;">日志列表</span>
          <div style="display: flex; gap: 12px; align-items: center;">
            <span style="color: #9ca3af; font-size: 13px;">
              共 {{ total }} 条日志
            </span>
            <el-switch 
              v-model="autoRefresh" 
              active-text="自动刷新" 
              @change="toggleAutoRefresh"
            />
          </div>
        </div>
      </template>
      
      <div class="log-container" v-loading="loading">
        <div 
          v-if="filteredLogs.length === 0" 
          style="text-align: center; padding: 40px;"
        >
          <el-empty description="暂无日志数据" />
        </div>
        
        <div 
          v-for="log in filteredLogs" 
          :key="log.id" 
          class="log-item"
          :class="`log-${log.level.toLowerCase()}`"
        >
          <div class="log-header">
            <div style="display: flex; align-items: center; gap: 12px;">
              <el-tag 
                :type="getLevelTagType(log.level)" 
                size="small"
                style="min-width: 60px; text-align: center;"
              >
                {{ log.level }}
              </el-tag>
              <span class="log-timestamp">
                {{ formatDate(log.timestamp) }}
              </span>
              <span class="log-source" v-if="log.source">
                [{{ log.source }}]
              </span>
            </div>
            <el-button 
              text 
              size="small" 
              @click="showLogDetail(log)"
            >
              <el-icon><View /></el-icon>
              详情
            </el-button>
          </div>
          <div class="log-message">
            <el-input
              v-model="log.message"
              type="textarea"
              :rows="log.message.includes('\n') ? 3 : 1"
              readonly
              resize="none"
              style="font-family: 'Consolas', 'Monaco', monospace; font-size: 13px;"
            />
          </div>
          <div v-if="log.metadata && Object.keys(log.metadata).length > 0" class="log-metadata">
            <el-tag 
              v-for="(value, key) in log.metadata" 
              :key="key" 
              size="small" 
              effect="plain"
              style="margin-right: 6px;"
            >
              {{ key }}: {{ typeof value === 'object' ? JSON.stringify(value) : value }}
            </el-tag>
          </div>
        </div>
      </div>
      
      <div style="margin-top: 20px; display: flex; justify-content: flex-end;">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[20, 50, 100, 200]"
          :total="total"
          layout="total, sizes, prev, pager, next"
        />
      </div>
    </el-card>

    <el-dialog 
      v-model="logDetailVisible" 
      title="日志详情" 
      width="700px"
    >
      <el-descriptions :column="1" border v-if="selectedLog">
        <el-descriptions-item label="日志级别">
          <el-tag :type="getLevelTagType(selectedLog.level)">
            {{ selectedLog.level }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="时间">
          {{ formatDate(selectedLog.timestamp) }}
        </el-descriptions-item>
        <el-descriptions-item label="来源" v-if="selectedLog.source">
          {{ selectedLog.source }}
        </el-descriptions-item>
        <el-descriptions-item label="消息">
          <pre style="white-space: pre-wrap; word-break: break-all; margin: 0; background: #f5f5f5; padding: 12px; border-radius: 4px;">
{{ selectedLog.message }}
          </pre>
        </el-descriptions-item>
        <el-descriptions-item label="元数据" v-if="selectedLog.metadata">
          <pre style="white-space: pre-wrap; margin: 0; background: #f5f5f5; padding: 12px; border-radius: 4px;">
{{ JSON.stringify(selectedLog.metadata, null, 2) }}
          </pre>
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, reactive, onMounted, onUnmounted } from 'vue'
import { servicesAPI, logsAPI } from '@/api'
import dayjs from 'dayjs'

const logs = ref([])
const services = ref([])
const loading = ref(false)

const filterService = ref(null)
const filterLevel = ref([])
const searchTerm = ref('')
const timeRange = ref([
  dayjs().subtract(24, 'hour').toDate(),
  dayjs().toDate()
])

const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

const autoRefresh = ref(false)
let refreshInterval = null

const logDetailVisible = ref(false)
const selectedLog = ref(null)

const levelCounts = reactive({
  'DEBUG': 0,
  'INFO': 0,
  'WARN': 0,
  'ERROR': 0
})

const filteredLogs = computed(() => {
  let result = logs.value
  
  if (filterLevel.value.length > 0) {
    result = result.filter(l => filterLevel.value.includes(l.level))
  }
  
  if (searchTerm.value) {
    const term = searchTerm.value.toLowerCase()
    result = result.filter(l => 
      l.message.toLowerCase().includes(term) ||
      (l.source && l.source.toLowerCase().includes(term))
    )
  }
  
  return result
})

const formatDate = (date) => {
  return dayjs(date).format('YYYY-MM-DD HH:mm:ss.SSS')
}

const getLevelTagType = (level) => {
  const map = {
    'DEBUG': 'info',
    'INFO': 'success',
    'WARN': 'warning',
    'ERROR': 'danger',
    'FATAL': 'danger'
  }
  return map[level] || 'info'
}

const toggleLevelFilter = (level) => {
  const index = filterLevel.value.indexOf(level)
  if (index > -1) {
    filterLevel.value.splice(index, 1)
  } else {
    filterLevel.value = [level]
  }
}

const showLogDetail = (log) => {
  selectedLog.value = log
  logDetailVisible.value = true
}

const loadServices = async () => {
  try {
    const response = await servicesAPI.getAll()
    services.value = response.data
  } catch (error) {
    console.error('Failed to load services:', error)
    services.value = [
      { id: 1, name: 'API Gateway' },
      { id: 2, name: 'User Service' },
      { id: 3, name: 'Payment Service' }
    ]
  }
}

const loadLogs = async () => {
  loading.value = true
  try {
    const params = {
      limit: pageSize.value,
      offset: (currentPage.value - 1) * pageSize.value
    }
    
    if (filterService.value) {
      params.service_id = filterService.value
    }
    if (timeRange.value?.length === 2) {
      params.start_time = timeRange.value[0].toISOString()
      params.end_time = timeRange.value[1].toISOString()
    }
    
    const response = await logsAPI.getAll(params)
    logs.value = response.data
    total.value = response.data.length
    
    updateLevelCounts()
  } catch (error) {
    console.error('Failed to load logs:', error)
    generateMockLogs()
  } finally {
    loading.value = false
  }
}

const generateMockLogs = () => {
  const now = dayjs()
  const mockLogs = []
  const levels = ['DEBUG', 'INFO', 'WARN', 'ERROR']
  const sources = ['api', 'db', 'cache', 'auth', 'http']
  const messages = [
    'Request processed successfully',
    'User authentication failed',
    'Database connection established',
    'Cache invalidation triggered',
    'Slow query detected (500ms)',
    'Rate limit exceeded',
    'Payment processed successfully',
    'Email sent to user@example.com',
    'WebSocket connection opened',
    'Configuration reloaded'
  ]
  
  for (let i = 0; i < 30; i++) {
    const level = levels[Math.floor(Math.random() * levels.length)]
    mockLogs.push({
      id: i + 1,
      level: level,
      message: messages[Math.floor(Math.random() * messages.length)] + ` - Log entry #${i + 1}`,
      source: sources[Math.floor(Math.random() * sources.length)],
      metadata: {
        request_id: `req-${Math.random().toString(36).substr(2, 9)}`,
        user_id: Math.floor(Math.random() * 1000),
        duration_ms: Math.floor(Math.random() * 1000)
      },
      timestamp: now.subtract(i, 'minute').toISOString()
    })
  }
  
  logs.value = mockLogs
  total.value = mockLogs.length
  updateLevelCounts()
}

const updateLevelCounts = () => {
  levelCounts['DEBUG'] = logs.value.filter(l => l.level === 'DEBUG').length
  levelCounts['INFO'] = logs.value.filter(l => l.level === 'INFO').length
  levelCounts['WARN'] = logs.value.filter(l => l.level === 'WARN').length
  levelCounts['ERROR'] = logs.value.filter(l => l.level === 'ERROR').length
}

const toggleAutoRefresh = (val) => {
  if (val) {
    refreshInterval = setInterval(() => {
      loadLogs()
    }, 5000)
  } else {
    if (refreshInterval) {
      clearInterval(refreshInterval)
      refreshInterval = null
    }
  }
}

onMounted(() => {
  loadServices()
  loadLogs()
})

onUnmounted(() => {
  if (refreshInterval) {
    clearInterval(refreshInterval)
  }
})
</script>

<style scoped>
.logs-page {
  width: 100%;
}

.log-container {
  max-height: 600px;
  overflow-y: auto;
}

.log-item {
  padding: 12px 16px;
  border-bottom: 1px solid #f0f0f0;
  border-left: 4px solid #e5e7eb;
  transition: all 0.2s;
}

.log-item:hover {
  background-color: #fafafa;
}

.log-item.log-debug {
  border-left-color: #9ca3af;
}

.log-item.log-info {
  border-left-color: #3b82f6;
}

.log-item.log-warn {
  border-left-color: #f59e0b;
  background-color: #fffbeb;
}

.log-item.log-error {
  border-left-color: #ef4444;
  background-color: #fef2f2;
}

.log-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}

.log-timestamp {
  color: #6b7280;
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 12px;
}

.log-source {
  color: #8b5cf6;
  font-size: 12px;
}

.log-message {
  margin-bottom: 8px;
}

.log-metadata {
  padding-top: 8px;
  border-top: 1px dashed #e5e7eb;
}
</style>
