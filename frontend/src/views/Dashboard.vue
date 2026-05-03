<template>
  <div class="dashboard-container">
    <div class="page-header">
      <h2>系统概览</h2>
      <el-button type="primary" @click="refreshDashboard">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>
    
    <!-- 统计卡片行 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6" v-for="stat in statsCards" :key="stat.title">
        <el-card class="stat-card" :body-style="{ padding: '20px' }">
          <div class="stat-content">
            <div class="stat-icon" :style="{ backgroundColor: stat.color }">
              <el-icon :size="28" color="#fff">
                <component :is="stat.icon" />
              </el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stat.value }}</div>
              <div class="stat-title">{{ stat.title }}</div>
              <div class="stat-trend" :class="stat.trendType">
                <el-icon v-if="stat.trendType === 'up'"><TrendCharts /></el-icon>
                <el-icon v-else><TrendCharts /></el-icon>
                {{ stat.trendValue }}%
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- 图表行 -->
    <el-row :gutter="20" class="charts-row">
      <el-col :span="14">
        <el-card class="chart-card">
          <template #header>
            <div class="card-header">
              <span>请求趋势</span>
              <el-select v-model="timeRange" size="small" style="width: 120px">
                <el-option label="最近1小时" value="1h" />
                <el-option label="最近6小时" value="6h" />
                <el-option label="最近24小时" value="24h" />
                <el-option label="最近7天" value="7d" />
              </el-select>
            </div>
          </template>
          <div ref="lineChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
      
      <el-col :span="10">
        <el-card class="chart-card">
          <template #header>
            <span>日志级别分布</span>
          </template>
          <div ref="pieChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- 活跃警报和最近追踪 -->
    <el-row :gutter="20" class="bottom-row">
      <el-col :span="12">
        <el-card class="list-card">
          <template #header>
            <div class="card-header">
              <span>活跃警报</span>
              <el-button type="text" @click="$router.push('/alerts/rules')">查看全部</el-button>
            </div>
          </template>
          <el-table :data="activeAlerts" style="width: 100%" v-loading="alertsLoading">
            <el-table-column prop="title" label="标题" min-width="200" />
            <el-table-column prop="severity" label="级别" width="100">
              <template #default="{ row }">
                <el-tag :type="getSeverityType(row.severity)" size="small">
                  {{ row.severity }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="created_at" label="时间" width="180">
              <template #default="{ row }">
                {{ formatTime(row.created_at) }}
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="activeAlerts.length === 0 && !alertsLoading" description="暂无活跃警报" />
        </el-card>
      </el-col>
      
      <el-col :span="12">
        <el-card class="list-card">
          <template #header>
            <div class="card-header">
              <span>最近追踪</span>
              <el-button type="text" @click="$router.push('/traces')">查看全部</el-button>
            </div>
          </template>
          <el-table :data="recentTraces" style="width: 100%" v-loading="tracesLoading">
            <el-table-column prop="trace_id" label="追踪ID" width="200">
              <template #default="{ row }">
                <el-button type="text" @click="viewTrace(row.trace_id)">
                  {{ row.trace_id?.slice(0, 16) }}...
                </el-button>
              </template>
            </el-table-column>
            <el-table-column prop="span_count" label="跨度数" width="80" />
            <el-table-column prop="total_duration_μs" label="耗时" width="100">
              <template #default="{ row }">
                {{ formatDuration(row.total_duration_μs) }}
              </template>
            </el-table-column>
            <el-table-column prop="start_time" label="时间" width="150">
              <template #default="{ row }">
                {{ formatTime(row.start_time) }}
              </template>
            </el-table-column>
          </el-table>
          <el-empty v-if="recentTraces.length === 0 && !tracesLoading" description="暂无追踪数据" />
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted, onUnmounted, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import * as echarts from 'echarts'
import { ElMessage } from 'element-plus'
import {
  Refresh, TrendCharts, Server, Document, Bell, Clock
} from '@element-plus/icons-vue'
import api from '@/api'

const router = useRouter()

const lineChartRef = ref<HTMLElement>()
const pieChartRef = ref<HTMLElement>()
let lineChart: echarts.ECharts | null = null
let pieChart: echarts.ECharts | null = null

const timeRange = ref('1h')
const alertsLoading = ref(false)
const tracesLoading = ref(false)
const activeAlerts = ref<any[]>([])
const recentTraces = ref<any[]>([])

// 统计卡片数据
const statsCards = ref([
  { title: '活跃服务', value: '12', icon: 'Server', color: '#409EFF', trendValue: '5.2', trendType: 'up' },
  { title: '错误日志', value: '23', icon: 'Document', color: '#F56C6C', trendValue: '12.5', trendType: 'down' },
  { title: '活跃警报', value: '3', icon: 'Bell', color: '#E6A23C', trendValue: '0', trendType: 'up' },
  { title: '平均响应', value: '45ms', icon: 'Clock', color: '#67C23A', trendValue: '8.3', trendType: 'down' }
])

// 初始化折线图
const initLineChart = () => {
  if (!lineChartRef.value) return
  
  lineChart = echarts.init(lineChartRef.value)
  
  const option: echarts.EChartsOption = {
    tooltip: {
      trigger: 'axis'
    },
    legend: {
      data: ['请求数', '错误数']
    },
    grid: {
      left: '3%',
      right: '4%',
      bottom: '3%',
      containLabel: true
    },
    xAxis: {
      type: 'category',
      boundaryGap: false,
      data: ['00:00', '02:00', '04:00', '06:00', '08:00', '10:00', '12:00']
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: '请求数',
        type: 'line',
        smooth: true,
        areaStyle: { opacity: 0.3 },
        data: [120, 132, 101, 134, 90, 230, 210]
      },
      {
        name: '错误数',
        type: 'line',
        smooth: true,
        areaStyle: { opacity: 0.3, color: '#F56C6C' },
        lineStyle: { color: '#F56C6C' },
        itemStyle: { color: '#F56C6C' },
        data: [12, 8, 15, 5, 3, 10, 8]
      }
    ]
  }
  
  lineChart.setOption(option)
}

// 初始化饼图
const initPieChart = () => {
  if (!pieChartRef.value) return
  
  pieChart = echarts.init(pieChartRef.value)
  
  const option: echarts.EChartsOption = {
    tooltip: {
      trigger: 'item'
    },
    legend: {
      orient: 'vertical',
      left: 'left'
    },
    series: [
      {
        name: '日志级别',
        type: 'pie',
        radius: ['40%', '70%'],
        avoidLabelOverlap: false,
        itemStyle: {
          borderRadius: 10,
          borderColor: '#fff',
          borderWidth: 2
        },
        label: {
          show: true,
          formatter: '{b}: {c} ({d}%)'
        },
        data: [
          { value: 1048, name: 'INFO', itemStyle: { color: '#409EFF' } },
          { value: 735, name: 'DEBUG', itemStyle: { color: '#909399' } },
          { value: 580, name: 'WARN', itemStyle: { color: '#E6A23C' } },
          { value: 234, name: 'ERROR', itemStyle: { color: '#F56C6C' } },
          { value: 148, name: 'FATAL', itemStyle: { color: '#C03636' } }
        ]
      }
    ]
  }
  
  pieChart.setOption(option)
}

// 获取活跃警报
const fetchActiveAlerts = async () => {
  alertsLoading.value = true
  try {
    const response = await api.get('/alerts/active')
    if (response.data.success) {
      activeAlerts.value = response.data.data.alerts || []
    }
  } catch (error) {
    console.error('获取活跃警报失败:', error)
  } finally {
    alertsLoading.value = false
  }
}

// 获取最近追踪
const fetchRecentTraces = async () => {
  tracesLoading.value = true
  try {
    const response = await api.get('/traces', { params: { limit: 5 } })
    if (response.data.success) {
      recentTraces.value = response.data.data.traces || []
    }
  } catch (error) {
    console.error('获取最近追踪失败:', error)
  } finally {
    tracesLoading.value = false
  }
}

// 刷新仪表盘
const refreshDashboard = () => {
  fetchActiveAlerts()
  fetchRecentTraces()
  ElMessage.success('数据已刷新')
}

// 查看追踪详情
const viewTrace = (traceId: string) => {
  router.push(`/traces?trace_id=${traceId}`)
}

// 获取严重程度类型
const getSeverityType = (severity: string) => {
  const typeMap: Record<string, string> = {
    'critical': 'danger',
    'error': 'danger',
    'warning': 'warning',
    'info': 'info',
    'debug': 'info'
  }
  return typeMap[severity?.toLowerCase()] || 'info'
}

// 格式化时间
const formatTime = (time: string) => {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}

// 格式化持续时间
const formatDuration = (duration: number) => {
  if (!duration) return '-'
  if (duration < 1000) return `${duration}μs`
  if (duration < 1_000_000) return `${(duration / 1000).toFixed(2)}ms`
  return `${(duration / 1_000_000).toFixed(2)}s`
}

// 窗口大小变化时重绘图表
const handleResize = () => {
  lineChart?.resize()
  pieChart?.resize()
}

onMounted(() => {
  nextTick(() => {
    initLineChart()
    initPieChart()
  })
  fetchActiveAlerts()
  fetchRecentTraces()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  lineChart?.dispose()
  pieChart?.dispose()
  window.removeEventListener('resize', handleResize)
})
</script>

<style scoped>
.dashboard-container {
  height: 100%;
}

.page-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 20px;
}

.page-header h2 {
  margin: 0;
  color: #303133;
}

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  cursor: pointer;
  transition: all 0.3s;
}

.stat-card:hover {
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.15);
}

.stat-content {
  display: flex;
  align-items: center;
}

.stat-icon {
  width: 60px;
  height: 60px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 16px;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 28px;
  font-weight: bold;
  color: #303133;
  line-height: 1.2;
}

.stat-title {
  font-size: 14px;
  color: #909399;
  margin-top: 4px;
}

.stat-trend {
  font-size: 12px;
  margin-top: 4px;
}

.stat-trend.up {
  color: #67C23A;
}

.stat-trend.down {
  color: #F56C6C;
}

.charts-row {
  margin-bottom: 20px;
}

.chart-card {
  height: 400px;
}

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.chart-container {
  width: 100%;
  height: 320px;
}

.bottom-row {
  margin-bottom: 20px;
}

.list-card {
  min-height: 300px;
}
</style>
