<template>
  <div class="metrics-page">
    <div class="search-bar">
      <el-select 
        v-model="filterService" 
        placeholder="选择服务" 
        clearable 
        @change="loadMetrics"
        style="width: 200px;"
      >
        <el-option 
          v-for="service in services" 
          :key="service.id" 
          :label="service.name" 
          :value="service.id" 
        />
      </el-select>
      
      <el-select 
        v-model="filterMetric" 
        placeholder="选择指标" 
        clearable 
        @change="loadMetrics"
        style="width: 200px;"
        :disabled="!filterService"
      >
        <el-option 
          v-for="name in metricNames" 
          :key="name" 
          :label="name" 
          :value="name" 
        />
      </el-select>
      
      <el-date-picker
        v-model="timeRange"
        type="datetimerange"
        range-separator="至"
        start-placeholder="开始时间"
        end-placeholder="结束时间"
        @change="loadMetrics"
        style="width: 350px;"
      />
      
      <el-button type="primary" @click="loadMetrics">
        <el-icon><Refresh /></el-icon>
        查询
      </el-button>
    </div>

    <el-row :gutter="24" style="margin-bottom: 24px;">
      <el-col :span="6" v-for="stat in stats" :key="stat.key">
        <div class="card" style="text-align: center;">
          <div style="font-size: 28px; font-weight: 700; color: #409eff;">
            {{ stat.value }}
          </div>
          <div style="font-size: 14px; color: #6b7280; margin-top: 8px;">
            {{ stat.label }}
          </div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="24">
      <el-col :span="16">
        <div class="card">
          <h3 style="margin-bottom: 16px; font-size: 16px; font-weight: 600;">
            指标趋势图
          </h3>
          <div class="chart-container" style="height: 400px;">
            <Line :data="chartData" :options="chartOptions" />
          </div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="card">
          <h3 style="margin-bottom: 16px; font-size: 16px; font-weight: 600;">
            指标统计
          </h3>
          <el-descriptions :column="1" border v-if="metricStats">
            <el-descriptions-item label="最小值">
              {{ metricStats.min?.toFixed(2) || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="最大值">
              {{ metricStats.max?.toFixed(2) || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="平均值">
              {{ metricStats.avg?.toFixed(2) || '-' }}
            </el-descriptions-item>
            <el-descriptions-item label="数据点数">
              {{ metricStats.count || 0 }}
            </el-descriptions-item>
          </el-descriptions>
          <el-empty v-else description="选择指标查看统计" style="padding: 40px 0;" />
        </div>
      </el-col>
    </el-row>

    <el-card style="margin-top: 24px;">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="font-weight: 600;">指标数据列表</span>
        </div>
      </template>
      
      <el-table :data="metrics" style="width: 100%" v-loading="loading">
        <el-table-column prop="name" label="指标名称" min-width="150" />
        <el-table-column prop="value" label="值" width="120">
          <template #default="{ row }">
            <span style="font-family: monospace; font-weight: 500;">
              {{ row.value.toFixed(2) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="unit" label="单位" width="80">
          <template #default="{ row }">
            {{ row.unit || '-' }}
          </template>
        </el-table-column>
        <el-table-column prop="labels" label="标签" min-width="200">
          <template #default="{ row }">
            <el-tag 
              v-for="(value, key) in row.labels" 
              :key="key" 
              size="small" 
              style="margin-right: 4px;"
            >
              {{ key }}: {{ value }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="timestamp" label="时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.timestamp) }}
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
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
import { servicesAPI, metricsAPI } from '@/api'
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

const metrics = ref([])
const services = ref([])
const metricNames = ref([])
const loading = ref(false)

const filterService = ref(null)
const filterMetric = ref('')
const timeRange = ref([
  dayjs().subtract(24, 'hour').toDate(),
  dayjs().toDate()
])

const metricStats = ref(null)

const stats = ref([
  { key: 'total', value: 0, label: '总指标数' },
  { key: 'unique', value: 0, label: '唯一指标' },
  { key: 'services', value: 0, label: '监控服务' },
  { key: 'avg_rate', value: 0, label: '平均采集率' }
])

const chartData = reactive({
  labels: [],
  datasets: [
    {
      label: '指标值',
      data: [],
      borderColor: '#409eff',
      backgroundColor: 'rgba(64, 158, 255, 0.1)',
      fill: true,
      tension: 0.4
    }
  ]
})

const chartOptions = reactive({
  responsive: true,
  maintainAspectRatio: false,
  interaction: {
    intersect: false,
    mode: 'index'
  },
  plugins: {
    legend: {
      display: true,
      position: 'top'
    },
    tooltip: {
      enabled: true
    }
  },
  scales: {
    x: {
      display: true,
      title: {
        display: true,
        text: '时间'
      }
    },
    y: {
      display: true,
      title: {
        display: true,
        text: '值'
      },
      beginAtZero: false
    }
  }
})

const formatDate = (date) => {
  return dayjs(date).format('YYYY-MM-DD HH:mm:ss')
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

const loadMetricNames = async () => {
  if (!filterService.value) {
    metricNames.value = []
    return
  }
  
  try {
    const response = await metricsAPI.getNames(filterService.value)
    metricNames.value = response.data.metric_names
  } catch (error) {
    console.error('Failed to load metric names:', error)
    metricNames.value = ['cpu_usage', 'memory_usage', 'request_duration', 'error_rate', 'disk_usage']
  }
}

const loadMetrics = async () => {
  loading.value = true
  try {
    const params = { limit: 100 }
    
    if (filterService.value) {
      params.service_id = filterService.value
    }
    if (filterMetric.value) {
      params.metric_name = filterMetric.value
    }
    if (timeRange.value?.length === 2) {
      params.start_time = timeRange.value[0].toISOString()
      params.end_time = timeRange.value[1].toISOString()
    }
    
    const response = await metricsAPI.getAll(params)
    metrics.value = response.data.reverse()
    updateChart()
    updateStats()
  } catch (error) {
    console.error('Failed to load metrics:', error)
    generateMockData()
  } finally {
    loading.value = false
  }
}

const generateMockData = () => {
  const labels = []
  const data = []
  
  for (let i = 23; i >= 0; i--) {
    const time = dayjs().subtract(i, 'hour').format('HH:00')
    labels.push(time)
    data.push(Math.random() * 40 + 30)
  }
  
  chartData.labels = labels
  chartData.datasets[0].data = data
  chartData.datasets[0].label = filterMetric.value || '指标值'
  
  metricStats.value = {
    min: Math.min(...data),
    max: Math.max(...data),
    avg: data.reduce((a, b) => a + b, 0) / data.length,
    count: data.length
  }
  
  metrics.value = labels.map((label, i) => ({
    name: filterMetric.value || 'cpu_usage',
    value: data[i],
    unit: '%',
    labels: { environment: 'production', instance: 'server-01' },
    timestamp: dayjs().subtract(23 - i, 'hour').toISOString()
  }))
  
  stats.value = [
    { key: 'total', value: metrics.value.length, label: '总指标数' },
    { key: 'unique', value: 5, label: '唯一指标' },
    { key: 'services', value: services.value.length, label: '监控服务' },
    { key: 'avg_rate', value: '98.5%', label: '平均采集率' }
  ]
}

const updateChart = () => {
  if (metrics.value.length === 0) {
    chartData.labels = []
    chartData.datasets[0].data = []
    return
  }
  
  chartData.labels = metrics.value.map(m => 
    dayjs(m.timestamp).format('HH:mm:ss')
  )
  chartData.datasets[0].data = metrics.value.map(m => m.value)
  chartData.datasets[0].label = metrics.value[0]?.name || '指标值'
}

const updateStats = () => {
  if (metrics.value.length === 0) {
    metricStats.value = null
    return
  }
  
  const values = metrics.value.map(m => m.value)
  metricStats.value = {
    min: Math.min(...values),
    max: Math.max(...values),
    avg: values.reduce((a, b) => a + b, 0) / values.length,
    count: values.length
  }
  
  stats.value[0].value = metrics.value.length
}

onMounted(() => {
  loadServices()
  loadMetrics()
})
</script>

<style scoped>
.metrics-page {
  width: 100%;
}
</style>
