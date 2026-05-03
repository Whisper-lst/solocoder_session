<template>
  <div class="synthetic-results-page">
    <div style="margin-bottom: 20px;">
      <el-button text @click="$router.back()">
        <el-icon><ArrowLeft /></el-icon>
        返回检查列表
      </el-button>
    </div>

    <div class="search-bar">
      <el-select 
        v-model="filterCheck" 
        placeholder="选择检查" 
        clearable 
        style="width: 200px;"
        @change="loadResults"
      >
        <el-option 
          v-for="check in checks" 
          :key="check.id" 
          :label="check.name" 
          :value="check.id" 
        />
      </el-select>
      
      <el-select 
        v-model="filterResult" 
        placeholder="结果筛选" 
        clearable 
        style="width: 120px;"
      >
        <el-option label="成功" :value="true" />
        <el-option label="失败" :value="false" />
      </el-select>
      
      <el-date-picker
        v-model="timeRange"
        type="datetimerange"
        range-separator="至"
        start-placeholder="开始时间"
        end-placeholder="结束时间"
        style="width: 350px;"
      />
      
      <el-button type="primary" @click="loadResults">
        <el-icon><Search /></el-icon>
        查询
      </el-button>
    </div>

    <el-row :gutter="24" style="margin-bottom: 24px;">
      <el-col :span="6">
        <div class="card" style="text-align: center;">
          <div style="font-size: 12px; color: #9ca3af; margin-bottom: 4px;">成功率</div>
          <div style="font-size: 28px; font-weight: 700; color: #10b981;">
            {{ resultStats.successRate }}%
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card" style="text-align: center;">
          <div style="font-size: 12px; color: #9ca3af; margin-bottom: 4px;">平均响应时间</div>
          <div style="font-size: 28px; font-weight: 700; color: #409eff;">
            {{ resultStats.avgResponseTime }}ms
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card" style="text-align: center;">
          <div style="font-size: 12px; color: #9ca3af; margin-bottom: 4px;">成功次数</div>
          <div style="font-size: 28px; font-weight: 700; color: #10b981;">
            {{ resultStats.successCount }}
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card" style="text-align: center;">
          <div style="font-size: 12px; color: #9ca3af; margin-bottom: 4px;">失败次数</div>
          <div style="font-size: 28px; font-weight: 700; color: #ef4444;">
            {{ resultStats.failCount }}
          </div>
        </div>
      </el-col>
    </el-row>

    <el-row :gutter="24" style="margin-bottom: 24px;">
      <el-col :span="16">
        <div class="card">
          <h3 style="margin-bottom: 16px; font-size: 16px; font-weight: 600;">响应时间趋势</h3>
          <div class="chart-container" style="height: 300px;">
            <Line :data="responseTimeChartData" :options="chartOptions" />
          </div>
        </div>
      </el-col>
      <el-col :span="8">
        <div class="card">
          <h3 style="margin-bottom: 16px; font-size: 16px; font-weight: 600;">检查结果分布</h3>
          <div class="chart-container" style="height: 300px;">
            <Doughnut :data="resultChartData" :options="doughnutOptions" />
          </div>
        </div>
      </el-col>
    </el-row>

    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="font-weight: 600;">检查结果列表</span>
          <el-button @click="loadResults">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>
      
      <el-table 
        :data="filteredResults" 
        style="width: 100%" 
        v-loading="loading"
        row-class-name="result-row"
      >
        <el-table-column prop="timestamp" label="时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.timestamp) }}
          </template>
        </el-table-column>
        
        <el-table-column prop="is_success" label="结果" width="100">
          <template #default="{ row }">
            <el-tag :type="row.is_success ? 'success' : 'danger'" size="small">
              {{ row.is_success ? '成功' : '失败' }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="response_time_ms" label="响应时间(ms)" width="120">
          <template #default="{ row }">
            <span :style="row.response_time_ms > 500 ? 'color: #ef4444; font-weight: 600;' : ''">
              {{ row.response_time_ms ? row.response_time_ms.toFixed(2) : '-' }}
            </span>
          </template>
        </el-table-column>
        
        <el-table-column prop="status_code" label="状态码" width="100">
          <template #default="{ row }">
            <el-tag 
              v-if="row.status_code" 
              :type="row.status_code >= 400 ? 'danger' : 'success'" 
              size="small"
            >
              {{ row.status_code }}
            </el-tag>
            <span v-else class="text-gray">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="error_message" label="错误信息" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <span v-if="row.error_message" style="color: #ef4444;">
              {{ row.error_message }}
            </span>
            <span v-else class="text-gray">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="metadata" label="元数据" min-width="150">
          <template #default="{ row }">
            <el-tag 
              v-for="(value, key) in row.metadata" 
              :key="key" 
              size="small" 
              effect="plain"
              style="margin-right: 4px; margin-bottom: 4px;"
            >
              {{ key }}: {{ value }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="showResultDetail(row)">
              详情
            </el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <div style="margin-top: 20px; display: flex; justify-content: flex-end;">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next"
        />
      </div>
    </el-card>

    <el-dialog 
      v-model="resultDetailVisible" 
      title="检查结果详情" 
      width="600px"
      v-if="selectedResult"
    >
      <el-descriptions :column="2" border style="margin-bottom: 20px;">
        <el-descriptions-item label="检查时间">
          {{ formatDate(selectedResult.timestamp) }}
        </el-descriptions-item>
        <el-descriptions-item label="结果">
          <el-tag :type="selectedResult.is_success ? 'success' : 'danger'">
            {{ selectedResult.is_success ? '成功' : '失败' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="响应时间">
          {{ selectedResult.response_time_ms ? selectedResult.response_time_ms.toFixed(2) + 'ms' : '-' }}
        </el-descriptions-item>
        <el-descriptions-item label="状态码">
          <span v-if="selectedResult.status_code">
            <el-tag :type="selectedResult.status_code >= 400 ? 'danger' : 'success'">
              {{ selectedResult.status_code }}
            </el-tag>
          </span>
          <span v-else class="text-gray">-</span>
        </el-descriptions-item>
      </el-descriptions>
      
      <div v-if="selectedResult.error_message" style="margin-bottom: 20px;">
        <h4 style="margin-bottom: 8px; font-weight: 600; color: #ef4444;">错误信息</h4>
        <div style="background: #fef2f2; padding: 12px; border-radius: 4px; color: #991b1b;">
          {{ selectedResult.error_message }}
        </div>
      </div>
      
      <div v-if="selectedResult.metadata && Object.keys(selectedResult.metadata).length > 0">
        <h4 style="margin-bottom: 12px; font-weight: 600;">元数据</h4>
        <el-table 
          :data="Object.entries(selectedResult.metadata).map(([k, v]) => ({ key: k, value: v }))"
          size="small"
        >
          <el-table-column prop="key" label="键" width="200" />
          <el-table-column prop="value" label="值">
            <template #default="{ row }">
              <code style="background: #f5f5f5; padding: 2px 8px; border-radius: 4px; font-size: 12px;">
                {{ typeof row.value === 'object' ? JSON.stringify(row.value) : row.value }}
              </code>
            </template>
          </el-table-column>
        </el-table>
      </div>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, reactive, onMounted } from 'vue'
import { syntheticAPI } from '@/api'
import dayjs from 'dayjs'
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

const checks = ref([])
const results = ref([])
const loading = ref(false)

const filterCheck = ref(null)
const filterResult = ref(null)
const timeRange = ref([
  dayjs().subtract(24, 'hour').toDate(),
  dayjs().toDate()
])

const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

const resultDetailVisible = ref(false)
const selectedResult = ref(null)

const resultStats = reactive({
  successRate: 0,
  avgResponseTime: 0,
  successCount: 0,
  failCount: 0
})

const chartOptions = reactive({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: false
    }
  },
  scales: {
    y: {
      beginAtZero: true,
      title: {
        display: true,
        text: '响应时间 (ms)'
      }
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

const responseTimeChartData = reactive({
  labels: [],
  datasets: [
    {
      label: '响应时间',
      data: [],
      borderColor: '#409eff',
      backgroundColor: 'rgba(64, 158, 255, 0.1)',
      fill: true,
      tension: 0.4
    }
  ]
})

const resultChartData = reactive({
  labels: ['成功', '失败'],
  datasets: [
    {
      data: [0, 0],
      backgroundColor: ['#10b981', '#ef4444']
    }
  ]
})

const filteredResults = computed(() => {
  let result = results.value
  
  if (filterResult.value !== null) {
    result = result.filter(r => r.is_success === filterResult.value)
  }
  
  return result
})

const formatDate = (date) => {
  return dayjs(date).format('YYYY-MM-DD HH:mm:ss')
}

const loadChecks = async () => {
  try {
    const response = await syntheticAPI.getAll()
    checks.value = response.data
  } catch (error) {
    console.error('Failed to load checks:', error)
    checks.value = [
      { id: 1, name: 'API Gateway健康检查' },
      { id: 2, name: '数据库连接检查' },
      { id: 3, name: '外部API可用性' }
    ]
  }
}

const loadResults = async () => {
  loading.value = true
  try {
    const params = { limit: pageSize.value }
    if (filterCheck.value) {
      params.check_id = filterCheck.value
    }
    
    const response = await syntheticAPI.getResults(filterCheck.value || 1, params)
    results.value = response.data
    total.value = response.data.length
    updateStats()
    updateCharts()
  } catch (error) {
    console.error('Failed to load results:', error)
    generateMockResults()
  } finally {
    loading.value = false
  }
}

const generateMockResults = () => {
  const now = dayjs()
  const mockResults = []
  
  for (let i = 0; i < 50; i++) {
    const isSuccess = Math.random() > 0.15
    const responseTime = isSuccess ? Math.random() * 200 + 20 : null
    
    mockResults.push({
      id: i + 1,
      check_id: 1,
      is_success: isSuccess,
      response_time_ms: responseTime,
      status_code: isSuccess ? (Math.random() > 0.5 ? 200 : 204) : (Math.random() > 0.5 ? 500 : 503),
      error_message: isSuccess ? null : ['连接超时', 'SSL证书错误', 'DNS解析失败'][Math.floor(Math.random() * 3)],
      metadata: {
        check_type: 'http',
        target: 'https://api.example.com/health',
        method: 'GET'
      },
      timestamp: now.subtract(i * 10, 'minute').toISOString()
    })
  }
  
  results.value = mockResults
  total.value = mockResults.length
  updateStats()
  updateCharts()
}

const updateStats = () => {
  const successResults = results.value.filter(r => r.is_success)
  const failResults = results.value.filter(r => !r.is_success)
  
  resultStats.successCount = successResults.length
  resultStats.failCount = failResults.length
  
  if (results.value.length > 0) {
    resultStats.successRate = Math.round((successResults.length / results.value.length) * 100)
  } else {
    resultStats.successRate = 100
  }
  
  const responseTimes = successResults
    .filter(r => r.response_time_ms)
    .map(r => r.response_time_ms)
  
  if (responseTimes.length > 0) {
    resultStats.avgResponseTime = Math.round(
      responseTimes.reduce((a, b) => a + b, 0) / responseTimes.length
    )
  } else {
    resultStats.avgResponseTime = 0
  }
  
  resultChartData.datasets[0].data = [successResults.length, failResults.length]
}

const updateCharts = () => {
  const last24Results = results.value.slice(0, 24).reverse()
  
  responseTimeChartData.labels = last24Results.map(r => 
    dayjs(r.timestamp).format('HH:mm')
  )
  
  responseTimeChartData.datasets[0].data = last24Results.map(r => 
    r.response_time_ms || 0
  )
}

const showResultDetail = (result) => {
  selectedResult.value = result
  resultDetailVisible.value = true
}

onMounted(() => {
  loadChecks()
  loadResults()
})
</script>

<style scoped>
.synthetic-results-page {
  width: 100%;
}

.chart-container {
  width: 100%;
}

.result-row {
  cursor: pointer;
}

.text-gray {
  color: #9ca3af;
}
</style>
