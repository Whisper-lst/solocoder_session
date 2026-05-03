<template>
  <div class="traces-page">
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
      
      <el-input 
        v-model="searchTerm" 
        placeholder="搜索操作名称或Trace ID" 
        clearable 
        style="width: 300px;"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
      
      <el-select 
        v-model="filterStatus" 
        placeholder="状态筛选" 
        clearable 
        style="width: 150px;"
      >
        <el-option label="成功" value="OK" />
        <el-option label="错误" value="ERROR" />
      </el-select>
      
      <el-input-number 
        v-model="minDuration" 
        placeholder="最小耗时(ms)" 
        :min="0"
        style="width: 150px;"
      >
        <template #prepend>耗时 &gt;=</template>
      </el-input-number>
      
      <el-date-picker
        v-model="timeRange"
        type="datetimerange"
        range-separator="至"
        start-placeholder="开始时间"
        end-placeholder="结束时间"
        style="width: 350px;"
      />
      
      <el-button type="primary" @click="loadTraces">
        <el-icon><Search /></el-icon>
        查询
      </el-button>
    </div>

    <el-row :gutter="24" style="margin-bottom: 24px;">
      <el-col :span="6">
        <div class="card" style="text-align: center;">
          <div style="font-size: 28px; font-weight: 700; color: #409eff;">
            {{ traceStats.totalTraces }}
          </div>
          <div style="font-size: 13px; color: #6b7280; margin-top: 4px;">
            总Trace数
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card" style="text-align: center;">
          <div style="font-size: 28px; font-weight: 700; color: #10b981;">
            {{ traceStats.successTraces }}
          </div>
          <div style="font-size: 13px; color: #6b7280; margin-top: 4px;">
            成功Trace
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card" style="text-align: center;">
          <div style="font-size: 28px; font-weight: 700; color: #ef4444;">
            {{ traceStats.errorTraces }}
          </div>
          <div style="font-size: 13px; color: #6b7280; margin-top: 4px;">
            错误Trace
          </div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card" style="text-align: center;">
          <div style="font-size: 28px; font-weight: 700; color: #8b5cf6;">
            {{ traceStats.avgDuration }}ms
          </div>
          <div style="font-size: 13px; color: #6b7280; margin-top: 4px;">
            平均耗时
          </div>
        </div>
      </el-col>
    </el-row>

    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="font-weight: 600;">Trace列表</span>
          <el-button @click="loadTraces">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>
      
      <el-table 
        :data="filteredTraces" 
        style="width: 100%" 
        v-loading="loading"
        row-key="id"
        :tree-props="{ children: 'children', hasChildren: 'hasChildren' }"
        @row-click="showTraceDetail"
      >
        <el-table-column prop="trace_id" label="Trace ID" min-width="180">
          <template #default="{ row }">
            <span style="font-family: monospace; font-size: 12px; color: #8b5cf6;">
              {{ row.trace_id }}
            </span>
          </template>
        </el-table-column>
        
        <el-table-column prop="span_id" label="Span ID" width="150">
          <template #default="{ row }">
            <span style="font-family: monospace; font-size: 12px; color: #6b7280;">
              {{ row.span_id }}
            </span>
          </template>
        </el-table-column>
        
        <el-table-column prop="operation_name" label="操作名称" min-width="200">
          <template #default="{ row }">
            <div style="display: flex; align-items: center; gap: 8px;">
              <el-icon v-if="row.parent_span_id" :size="16" style="color: #9ca3af;">
                <ArrowRight />
              </el-icon>
              <span style="font-weight: 500;">{{ row.operation_name }}</span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="duration_ms" label="耗时(ms)" width="120">
          <template #default="{ row }">
            <el-progress 
              :percentage="Math.min(row.duration_ms / 10, 100)" 
              :stroke-width="10"
              :color="getDurationColor(row.duration_ms)"
              style="width: 100px;"
            >
              <template #default="{ percentage }">
                <span style="font-size: 12px; font-weight: 500;">{{ row.duration_ms }}</span>
              </template>
            </el-progress>
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'OK' ? 'success' : 'danger'" size="small">
              {{ row.status }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="start_time" label="开始时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.start_time) }}
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="120" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click.stop="showTraceDetail(row)">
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
      v-model="traceDetailVisible" 
      title="Trace详情" 
      width="800px"
      v-if="selectedTrace"
    >
      <el-descriptions :column="2" border style="margin-bottom: 20px;">
        <el-descriptions-item label="Trace ID">
          <span style="font-family: monospace;">{{ selectedTrace.trace_id }}</span>
        </el-descriptions-item>
        <el-descriptions-item label="Span ID">
          <span style="font-family: monospace;">{{ selectedTrace.span_id }}</span>
        </el-descriptions-item>
        <el-descriptions-item label="操作名称">
          {{ selectedTrace.operation_name }}
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="selectedTrace.status === 'OK' ? 'success' : 'danger'">
            {{ selectedTrace.status }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="开始时间">
          {{ formatDate(selectedTrace.start_time) }}
        </el-descriptions-item>
        <el-descriptions-item label="结束时间">
          {{ formatDate(selectedTrace.end_time) }}
        </el-descriptions-item>
        <el-descriptions-item label="耗时" :span="2">
          <span style="font-size: 18px; font-weight: 600;">
            {{ selectedTrace.duration_ms }}ms
          </span>
        </el-descriptions-item>
      </el-descriptions>
      
      <div v-if="selectedTrace.attributes && Object.keys(selectedTrace.attributes).length > 0">
        <h4 style="margin-bottom: 12px; font-weight: 600;">属性</h4>
        <el-table :data="Object.entries(selectedTrace.attributes).map(([k, v]) => ({ key: k, value: v }))">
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
import { ElMessage } from 'element-plus'
import { servicesAPI, tracesAPI } from '@/api'
import dayjs from 'dayjs'

const traces = ref([])
const services = ref([])
const loading = ref(false)

const filterService = ref(null)
const searchTerm = ref('')
const filterStatus = ref('')
const minDuration = ref(null)
const timeRange = ref([
  dayjs().subtract(24, 'hour').toDate(),
  dayjs().toDate()
])

const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

const traceDetailVisible = ref(false)
const selectedTrace = ref(null)

const traceStats = reactive({
  totalTraces: 0,
  successTraces: 0,
  errorTraces: 0,
  avgDuration: 0
})

const filteredTraces = computed(() => {
  let result = traces.value
  
  if (searchTerm.value) {
    const term = searchTerm.value.toLowerCase()
    result = result.filter(t => 
      t.operation_name.toLowerCase().includes(term) ||
      t.trace_id.toLowerCase().includes(term)
    )
  }
  
  if (filterStatus.value) {
    result = result.filter(t => t.status === filterStatus.value)
  }
  
  if (minDuration.value) {
    result = result.filter(t => t.duration_ms >= minDuration.value)
  }
  
  return result
})

const formatDate = (date) => {
  return dayjs(date).format('YYYY-MM-DD HH:mm:ss.SSS')
}

const getDurationColor = (duration) => {
  if (duration > 500) return '#ef4444'
  if (duration > 200) return '#f59e0b'
  return '#10b981'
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

const loadTraces = async () => {
  loading.value = true
  try {
    const params = { limit: pageSize.value }
    if (filterService.value) {
      params.service_id = filterService.value
    }
    
    const response = await tracesAPI.getAll(params)
    traces.value = response.data
    total.value = response.data.length
    updateStats()
  } catch (error) {
    console.error('Failed to load traces:', error)
    generateMockTraces()
  } finally {
    loading.value = false
  }
}

const generateMockTraces = () => {
  const now = dayjs()
  const mockTraces = []
  const traceIds = [
    'trace-abc123',
    'trace-def456',
    'trace-ghi789',
    'trace-jkl012',
    'trace-mno345'
  ]
  
  const operations = [
    'GET /api/users',
    'POST /api/payments',
    'GET /api/products',
    'PUT /api/orders',
    'DELETE /api/cart'
  ]
  
  for (let i = 0; i < 20; i++) {
    const traceId = traceIds[Math.floor(Math.random() * traceIds.length)]
    const duration = Math.floor(Math.random() * 500) + 50
    
    mockTraces.push({
      id: i + 1,
      trace_id: traceId,
      span_id: `span-${i + 1}`,
      parent_span_id: i % 3 === 0 ? null : `span-${i}`,
      operation_name: operations[Math.floor(Math.random() * operations.length)],
      duration_ms: duration,
      status: duration > 400 ? 'ERROR' : 'OK',
      start_time: now.subtract(i, 'minute').toISOString(),
      end_time: now.subtract(i, 'minute').add(duration, 'millisecond').toISOString(),
      attributes: {
        'http.method': ['GET', 'POST', 'PUT', 'DELETE'][Math.floor(Math.random() * 4)],
        'http.status_code': duration > 400 ? 500 : 200,
        'db.query': duration > 200 ? 'SELECT * FROM large_table' : null,
        'user.id': Math.floor(Math.random() * 1000)
      }
    })
  }
  
  traces.value = mockTraces
  total.value = mockTraces.length
  updateStats()
}

const updateStats = () => {
  traceStats.totalTraces = traces.value.length
  traceStats.successTraces = traces.value.filter(t => t.status === 'OK').length
  traceStats.errorTraces = traces.value.filter(t => t.status === 'ERROR').length
  
  if (traces.value.length > 0) {
    const totalDuration = traces.value.reduce((sum, t) => sum + t.duration_ms, 0)
    traceStats.avgDuration = Math.round(totalDuration / traces.value.length)
  }
}

const showTraceDetail = (row) => {
  selectedTrace.value = row
  traceDetailVisible.value = true
}

onMounted(() => {
  loadServices()
  loadTraces()
})
</script>

<style scoped>
.traces-page {
  width: 100%;
}
</style>
