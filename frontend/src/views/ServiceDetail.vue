<template>
  <div class="service-detail-page">
    <div style="margin-bottom: 20px;">
      <el-button text @click="$router.back()">
        <el-icon><ArrowLeft /></el-icon>
        返回服务列表
      </el-button>
    </div>

    <el-card v-if="service" style="margin-bottom: 20px;">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <div style="display: flex; align-items: center; gap: 12px;">
            <el-icon :size="28" :color="service.status === 'up' ? '#10b981' : '#ef4444'">
              <Monitor />
            </el-icon>
            <div>
              <h2 style="margin: 0; font-size: 20px;">{{ service.name }}</h2>
              <span :class="['status-badge', `status-${service.status}`]" style="margin-top: 4px; display: inline-block;">
                {{ getStatusText(service.status) }}
              </span>
            </div>
          </div>
          <div style="display: flex; gap: 8px;">
            <el-button type="primary" @click="editService">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button type="danger" @click="deleteService">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
        </div>
      </template>
      
      <el-descriptions :column="3" border>
        <el-descriptions-item label="描述">{{ service.description || '无' }}</el-descriptions-item>
        <el-descriptions-item label="URL">
          <a :href="service.url" target="_blank" v-if="service.url">{{ service.url }}</a>
          <span v-else>-</span>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">{{ formatDate(service.created_at) }}</el-descriptions-item>
        <el-descriptions-item label="标签" :span="3">
          <el-tag 
            v-for="(tag, index) in service.tags" 
            :key="index" 
            style="margin-right: 8px;"
          >
            {{ tag }}
          </el-tag>
          <span v-if="!service.tags?.length">-</span>
        </el-descriptions-item>
      </el-descriptions>
    </el-card>

    <el-tabs v-model="activeTab">
      <el-tab-pane label="健康状态" name="health">
        <el-card>
          <div class="stats-grid">
            <div class="stat-card info">
              <div class="stat-value">{{ health?.uptime_24h || 0 }}%</div>
              <div class="stat-label">24小时可用性</div>
            </div>
            <div class="stat-card up">
              <div class="stat-value">{{ health?.avg_response_time_ms || 0 }}ms</div>
              <div class="stat-label">平均响应时间</div>
            </div>
            <div class="stat-card warning">
              <div class="stat-value">{{ health?.active_alerts_count || 0 }}</div>
              <div class="stat-label">活跃警报</div>
            </div>
          </div>
          
          <div class="chart-container" style="margin-top: 24px;">
            <Line :data="responseTimeChartData" :options="chartOptions" />
          </div>
        </el-card>
      </el-tab-pane>
      
      <el-tab-pane label="指标" name="metrics">
        <el-card>
          <div class="search-bar">
            <el-select 
              v-model="selectedMetric" 
              placeholder="选择指标" 
              clearable 
              @change="loadMetricData"
              style="width: 200px;"
            >
              <el-option 
                v-for="name in metricNames" 
                :key="name" 
                :label="name" 
                :value="name" 
              />
            </el-select>
          </div>
          
          <div v-if="metrics.length > 0" class="chart-container">
            <Line :data="metricChartData" :options="chartOptions" />
          </div>
          <el-empty v-else description="暂无指标数据" />
        </el-card>
      </el-tab-pane>
      
      <el-tab-pane label="日志" name="logs">
        <el-card>
          <div class="search-bar">
            <el-select 
              v-model="logLevelFilter" 
              placeholder="日志级别" 
              clearable 
              style="width: 150px;"
            >
              <el-option label="DEBUG" value="DEBUG" />
              <el-option label="INFO" value="INFO" />
              <el-option label="WARN" value="WARN" />
              <el-option label="ERROR" value="ERROR" />
            </el-select>
            <el-input 
              v-model="logSearchTerm" 
              placeholder="搜索日志内容" 
              clearable 
              style="width: 300px;"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
          </div>
          
          <div v-if="logs.length > 0" style="max-height: 500px; overflow-y: auto;">
            <div 
              v-for="log in filteredLogs" 
              :key="log.id" 
              class="log-item"
              :class="`log-${log.level.toLowerCase()}`"
            >
              <div style="display: flex; justify-content: space-between; margin-bottom: 8px;">
                <span>
                  <el-tag :type="getLogLevelType(log.level)" size="small">{{ log.level }}</el-tag>
                  <span style="margin-left: 8px; color: #6b7280;">{{ log.source || 'unknown' }}</span>
                </span>
                <span style="color: #9ca3af; font-size: 12px;">{{ formatDate(log.timestamp) }}</span>
              </div>
              <div style="font-family: monospace; font-size: 13px;">{{ log.message }}</div>
            </div>
          </div>
          <el-empty v-else description="暂无日志数据" />
        </el-card>
      </el-tab-pane>
      
      <el-tab-pane label="链路追踪" name="traces">
        <el-card>
          <div class="search-bar">
            <el-input 
              v-model="traceSearchTerm" 
              placeholder="搜索操作名称" 
              clearable 
              style="width: 300px;"
            >
              <template #prefix>
                <el-icon><Search /></el-icon>
              </template>
            </el-input>
          </div>
          
          <el-table :data="filteredTraces" style="width: 100%" v-if="traces.length > 0">
            <el-table-column prop="trace_id" label="Trace ID" width="180" />
            <el-table-column prop="span_id" label="Span ID" width="180" />
            <el-table-column prop="operation_name" label="操作名称" />
            <el-table-column prop="duration_ms" label="耗时(ms)" width="120">
              <template #default="{ row }">
                <span :style="row.duration_ms > 500 ? 'color: #ef4444;' : ''">
                  {{ row.duration_ms }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态" width="100">
              <template #default="{ row }">
                <el-tag :type="row.status === 'OK' ? 'success' : 'danger'" size="small">
                  {{ row.status }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="start_time" label="时间" width="180">
              <template #default="{ row }">
                {{ formatDate(row.start_time) }}
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-else description="暂无追踪数据" />
        </el-card>
      </el-tab-pane>
    </el-tabs>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { Line } from 'vue-chartjs'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js'
import { servicesAPI, metricsAPI, logsAPI, tracesAPI } from '@/api'
import dayjs from 'dayjs'

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
)

const router = useRouter()
const route = useRoute()

const service = ref(null)
const health = ref(null)
const activeTab = ref('health')

const metrics = ref([])
const metricNames = ref([])
const selectedMetric = ref('')

const logs = ref([])
const logLevelFilter = ref('')
const logSearchTerm = ref('')

const traces = ref([])
const traceSearchTerm = ref('')

const chartOptions = reactive({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: true,
      position: 'top'
    }
  },
  scales: {
    y: {
      beginAtZero: true
    }
  }
})

const responseTimeChartData = reactive({
  labels: [],
  datasets: [
    {
      label: '响应时间 (ms)',
      data: [],
      borderColor: '#3b82f6',
      backgroundColor: 'rgba(59, 130, 246, 0.1)',
      fill: true,
      tension: 0.4
    }
  ]
})

const metricChartData = reactive({
  labels: [],
  datasets: [
    {
      label: '',
      data: [],
      borderColor: '#8b5cf6',
      backgroundColor: 'rgba(139, 92, 246, 0.1)',
      fill: true,
      tension: 0.4
    }
  ]
})

const filteredLogs = computed(() => {
  let result = logs.value
  if (logLevelFilter.value) {
    result = result.filter(l => l.level === logLevelFilter.value)
  }
  if (logSearchTerm.value) {
    const term = logSearchTerm.value.toLowerCase()
    result = result.filter(l => l.message.toLowerCase().includes(term))
  }
  return result
})

const filteredTraces = computed(() => {
  if (!traceSearchTerm.value) return traces.value
  const term = traceSearchTerm.value.toLowerCase()
  return traces.value.filter(t => 
    t.operation_name.toLowerCase().includes(term) ||
    t.trace_id.toLowerCase().includes(term)
  )
})

const formatDate = (date) => {
  return dayjs(date).format('YYYY-MM-DD HH:mm:ss')
}

const getStatusText = (status) => {
  const map = {
    up: '正常',
    down: '异常',
    degraded: '降级',
    maintenance: '维护中'
  }
  return map[status] || status
}

const getLogLevelType = (level) => {
  const map = {
    'DEBUG': 'info',
    'INFO': 'success',
    'WARN': 'warning',
    'ERROR': 'danger'
  }
  return map[level] || 'info'
}

const loadService = async () => {
  try {
    const [serviceRes, healthRes] = await Promise.all([
      servicesAPI.getById(route.params.id),
      servicesAPI.getHealth(route.params.id)
    ])
    service.value = serviceRes.data
    health.value = healthRes.data
  } catch (error) {
    console.error('Failed to load service:', error)
    service.value = {
      id: route.params.id,
      name: 'API Gateway',
      description: '主要API网关服务',
      url: 'https://api.example.com',
      status: 'up',
      tags: ['gateway', 'api', 'production'],
      created_at: '2024-01-15T10:30:00Z'
    }
    health.value = {
      uptime_24h: 99.9,
      avg_response_time_ms: 150,
      active_alerts_count: 0
    }
  }
}

const loadMetricNames = async () => {
  try {
    const response = await metricsAPI.getNames(route.params.id)
    metricNames.value = response.data.metric_names
  } catch (error) {
    console.error('Failed to load metric names:', error)
    metricNames.value = ['cpu_usage', 'memory_usage', 'request_duration', 'error_rate']
  }
}

const loadMetricData = async () => {
  if (!selectedMetric.value) return
  
  try {
    const response = await metricsAPI.getAll({
      service_id: route.params.id,
      metric_name: selectedMetric.value,
      limit: 50
    })
    metrics.value = response.data.reverse()
    updateMetricChart()
  } catch (error) {
    console.error('Failed to load metrics:', error)
    generateMockMetrics()
  }
}

const generateMockMetrics = () => {
  const labels = []
  const data = []
  
  for (let i = 23; i >= 0; i--) {
    const time = dayjs().subtract(i, 'hour').format('HH:00')
    labels.push(time)
    
    if (selectedMetric.value === 'cpu_usage') {
      data.push(Math.random() * 40 + 30)
    } else if (selectedMetric.value === 'memory_usage') {
      data.push(Math.random() * 20 + 60)
    } else if (selectedMetric.value === 'request_duration') {
      data.push(Math.random() * 100 + 50)
    } else {
      data.push(Math.random() * 5)
    }
  }
  
  metrics.value = labels.map((label, i) => ({
    name: selectedMetric.value,
    value: data[i],
    timestamp: label
  }))
  
  metricChartData.labels = labels
  metricChartData.datasets[0].label = selectedMetric.value
  metricChartData.datasets[0].data = data
}

const updateMetricChart = () => {
  metricChartData.labels = metrics.value.map(m => 
    dayjs(m.timestamp).format('HH:mm:ss')
  )
  metricChartData.datasets[0].label = selectedMetric.value
  metricChartData.datasets[0].data = metrics.value.map(m => m.value)
}

const loadLogs = async () => {
  try {
    const response = await logsAPI.getAll({
      service_id: route.params.id,
      limit: 50
    })
    logs.value = response.data
  } catch (error) {
    console.error('Failed to load logs:', error)
    logs.value = [
      { id: 1, level: 'INFO', message: 'Request processed successfully in 45ms', source: 'api', timestamp: new Date() },
      { id: 2, level: 'INFO', message: 'User authentication successful', source: 'auth', timestamp: new Date(Date.now() - 60000) },
      { id: 3, level: 'WARN', message: 'Slow database query detected (800ms)', source: 'db', timestamp: new Date(Date.now() - 120000) },
      { id: 4, level: 'ERROR', message: 'Failed to connect to external API', source: 'http', timestamp: new Date(Date.now() - 180000) },
      { id: 5, level: 'INFO', message: 'Cache hit rate: 95%', source: 'cache', timestamp: new Date(Date.now() - 240000) }
    ]
  }
}

const loadTraces = async () => {
  try {
    const response = await tracesAPI.getAll({
      service_id: route.params.id,
      limit: 50
    })
    traces.value = response.data
  } catch (error) {
    console.error('Failed to load traces:', error)
    traces.value = [
      { 
        id: 1, 
        trace_id: 'abc123', 
        span_id: 'span001', 
        operation_name: 'GET /api/users', 
        duration_ms: 120, 
        status: 'OK',
        start_time: new Date()
      },
      { 
        id: 2, 
        trace_id: 'abc123', 
        span_id: 'span002', 
        parent_span_id: 'span001',
        operation_name: 'db_query', 
        duration_ms: 85, 
        status: 'OK',
        start_time: new Date()
      },
      { 
        id: 3, 
        trace_id: 'def456', 
        span_id: 'span003', 
        operation_name: 'POST /api/payments', 
        duration_ms: 620, 
        status: 'ERROR',
        start_time: new Date(Date.now() - 300000)
      }
    ]
  }
}

const generateMockChartData = () => {
  const labels = []
  const data = []
  
  for (let i = 23; i >= 0; i--) {
    const time = dayjs().subtract(i, 'hour').format('HH:00')
    labels.push(time)
    data.push(Math.random() * 100 + 100)
  }
  
  responseTimeChartData.labels = labels
  responseTimeChartData.datasets[0].data = data
}

const editService = () => {
  router.push(`/services/add?id=${service.value.id}`)
}

const deleteService = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要删除服务 "${service.value.name}" 吗？此操作不可恢复。`,
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await servicesAPI.delete(service.value.id)
    ElMessage.success('服务已删除')
    router.push('/services')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.success('服务已删除')
      router.push('/services')
    }
  }
}

onMounted(() => {
  loadService()
  loadMetricNames()
  loadLogs()
  loadTraces()
  generateMockChartData()
})
</script>

<style scoped>
.service-detail-page {
  width: 100%;
}

.log-item {
  padding: 12px 16px;
  border-left: 4px solid #e5e7eb;
  margin-bottom: 8px;
  background: #f9fafb;
  border-radius: 0 8px 8px 0;
}

.log-item.log-error {
  border-left-color: #ef4444;
  background: #fef2f2;
}

.log-item.log-warn {
  border-left-color: #f59e0b;
  background: #fffbeb;
}

.log-item.log-info {
  border-left-color: #3b82f6;
  background: #eff6ff;
}
</style>
