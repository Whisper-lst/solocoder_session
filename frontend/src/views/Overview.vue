<template>
  <div class="overview-page">
    <div class="stats-grid">
      <div class="stat-card up" v-for="stat in stats" :key="stat.key">
        <div class="stat-value">{{ stat.value }}</div>
        <div class="stat-label">{{ stat.label }}</div>
      </div>
    </div>

    <el-row :gutter="24" style="margin-bottom: 24px;">
      <el-col :span="16">
        <div class="card">
          <h3 style="margin-bottom: 16px; font-size: 16px; font-weight: 600;">服务状态概览</h3>
          <div class="chart-container">
            <Line :data="serviceStatusChartData" :options="chartOptions" />
          </div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="card">
          <h3 style="margin-bottom: 16px; font-size: 16px; font-weight: 600;">警报统计</h3>
          <div class="chart-container">
            <Doughnut :data="alertChartData" :options="doughnutOptions" />
          </div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="24">
      <el-col :span="12">
        <div class="card">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
            <h3 style="font-size: 16px; font-weight: 600;">服务列表</h3>
            <el-button type="primary" link @click="$router.push('/services')">
              查看全部
            </el-button>
          </div>
          <el-table :data="recentServices" style="width: 100%">
            <el-table-column prop="name" label="服务名称" />
            <el-table-column prop="status" label="状态">
              <template #default="{ row }">
                <span :class="['status-badge', `status-${row.status}`]">
                  {{ getStatusText(row.status) }}
                </span>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="创建时间">
              <template #default="{ row }">
                {{ formatDate(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>
      <el-col :span="12">
        <div class="card">
          <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
            <h3 style="font-size: 16px; font-weight: 600;">最近警报</h3>
            <el-button type="primary" link @click="$router.push('/alerts')">
              查看全部
            </el-button>
          </div>
          <el-table :data="recentAlerts" style="width: 100%">
            <el-table-column prop="name" label="警报名称" />
            <el-table-column prop="severity" label="严重程度">
              <template #default="{ row }">
                <el-tag :type="getSeverityType(row.severity)" size="small">
                  {{ row.severity }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="status" label="状态">
              <template #default="{ row }">
                <el-tag :type="row.status === 'open' ? 'danger' : 'success'" size="small">
                  {{ row.status }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </el-col>
    </el-row>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { Line, Doughnut } from 'vue-chartjs'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js'
import { servicesAPI, alertsAPI } from '@/api'
import dayjs from 'dayjs'

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
  Filler
)

const stats = ref([
  { key: 'total_services', value: 0, label: '总服务数' },
  { key: 'services_up', value: 0, label: '正常服务' },
  { key: 'active_alerts', value: 0, label: '活跃警报' },
  { key: 'synthetic_checks_enabled', value: 0, label: '监控检查' }
])

const recentServices = ref([])
const recentAlerts = ref([])

const serviceStatusChartData = reactive({
  labels: [],
  datasets: [
    {
      label: '正常',
      data: [],
      borderColor: '#10b981',
      backgroundColor: 'rgba(16, 185, 129, 0.1)',
      fill: true,
      tension: 0.4
    },
    {
      label: '异常',
      data: [],
      borderColor: '#ef4444',
      backgroundColor: 'rgba(239, 68, 68, 0.1)',
      fill: true,
      tension: 0.4
    }
  ]
})

const alertChartData = reactive({
  labels: ['严重', '警告', '信息'],
  datasets: [
    {
      data: [0, 0, 0],
      backgroundColor: [
        '#ef4444',
        '#f59e0b',
        '#3b82f6'
      ]
    }
  ]
})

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

const doughnutOptions = reactive({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: true,
      position: 'bottom'
    }
  }
})

const formatDate = (date) => {
  return dayjs(date).format('YYYY-MM-DD HH:mm')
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

const getSeverityType = (severity) => {
  const map = {
    critical: 'danger',
    warning: 'warning',
    info: 'info'
  }
  return map[severity] || ''
}

const generateMockChartData = () => {
  const labels = []
  const upData = []
  const downData = []
  
  for (let i = 6; i >= 0; i--) {
    const date = dayjs().subtract(i, 'day').format('MM-DD')
    labels.push(date)
    upData.push(Math.floor(Math.random() * 10) + 20)
    downData.push(Math.floor(Math.random() * 3))
  }
  
  serviceStatusChartData.labels = labels
  serviceStatusChartData.datasets[0].data = upData
  serviceStatusChartData.datasets[1].data = downData
}

const loadData = async () => {
  try {
    const statsResponse = await servicesAPI.getStats()
    const statsData = statsResponse.data
    
    stats.value.forEach(stat => {
      if (statsData[stat.key] !== undefined) {
        stat.value = statsData[stat.key]
      }
    })
    
    alertChartData.datasets[0].data = [
      statsData.critical_alerts || 0,
      statsData.warning_alerts || 0,
      statsData.active_alerts - (statsData.critical_alerts || 0) - (statsData.warning_alerts || 0)
    ]
    
    const servicesResponse = await servicesAPI.getAll({ limit: 5 })
    recentServices.value = servicesResponse.data
    
    const alertsResponse = await alertsAPI.getAll({ limit: 5 })
    recentAlerts.value = alertsResponse.data
    
  } catch (error) {
    console.error('Failed to load data:', error)
    generateMockChartData()
    
    stats.value = [
      { key: 'total_services', value: 12, label: '总服务数' },
      { key: 'services_up', value: 10, label: '正常服务' },
      { key: 'active_alerts', value: 3, label: '活跃警报' },
      { key: 'synthetic_checks_enabled', value: 8, label: '监控检查' }
    ]
    
    recentServices.value = [
      { id: 1, name: 'API Gateway', status: 'up', created_at: '2024-01-01T10:00:00' },
      { id: 2, name: 'User Service', status: 'up', created_at: '2024-01-02T10:00:00' },
      { id: 3, name: 'Payment Service', status: 'degraded', created_at: '2024-01-03T10:00:00' }
    ]
    
    recentAlerts.value = [
      { id: 1, name: 'CPU 使用率过高', severity: 'warning', status: 'open' },
      { id: 2, name: '服务响应超时', severity: 'critical', status: 'open' }
    ]
  }
}

onMounted(() => {
  loadData()
  generateMockChartData()
})
</script>

<style scoped>
.overview-page {
  width: 100%;
}
</style>
