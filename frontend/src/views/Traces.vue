<template>
  <div class="traces-container">
    <div class="page-header">
      <h2>分布式追踪</h2>
    </div>
    
    <!-- 搜索过滤 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="服务">
          <el-select v-model="searchForm.service" placeholder="全部服务" clearable filterable>
            <el-option v-for="s in services" :key="s" :label="s" :value="s" />
          </el-select>
        </el-form-item>
        <el-form-item label="操作">
          <el-select v-model="searchForm.operation" placeholder="全部操作" clearable filterable>
            <el-option v-for="o in operations" :key="o" :label="o" :value="o" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="全部状态" clearable>
            <el-option label="正常" value="ok" />
            <el-option label="错误" value="error" />
          </el-select>
        </el-form-item>
        <el-form-item label="时间范围">
          <el-date-picker
            v-model="searchForm.timeRange"
            type="datetimerange"
            range-separator="至"
            start-placeholder="开始时间"
            end-placeholder="结束时间"
            value-format="YYYY-MM-DD HH:mm:ss"
          />
        </el-form-item>
        <el-form-item>
          <el-button type="primary" @click="handleSearch">查询</el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <!-- 追踪列表 -->
    <el-card class="table-card">
      <template #header>
        <span>追踪列表</span>
      </template>
      <el-table
        :data="traces"
        v-loading="loading"
        style="width: 100%"
        @row-click="handleRowClick"
        :row-class-name="getRowClassName"
      >
        <el-table-column prop="trace_id" label="追踪ID" width="220">
          <template #default="{ row }">
            <el-button type="text" style="font-family: monospace">
              {{ row.trace_id }}
            </el-button>
          </template>
        </el-table-column>
        <el-table-column prop="span_count" label="跨度数" width="80" align="center" />
        <el-table-column prop="total_duration_μs" label="总耗时" width="120">
          <template #default="{ row }">
            <span :class="getDurationClass(row.total_duration_μs)">
              {{ formatDuration(row.total_duration_μs) }}
            </span>
          </template>
        </el-table-column>
        <el-table-column prop="start_time" label="开始时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.start_time) }}
          </template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row)" size="small">
              {{ getStatusText(row) }}
            </el-tag>
          </template>
        </el-table-column>
      </el-table>
      
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50]"
          :total="totalCount"
          layout="total, sizes, prev, pager, next"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>
    
    <!-- 追踪详情对话框 -->
    <el-dialog
      v-model="showDetailDialog"
      title="追踪详情"
      width="900px"
      :close-on-click-modal="false"
    >
      <div v-if="currentTrace" class="trace-detail">
        <el-descriptions :column="3" border size="small">
          <el-descriptions-item label="追踪ID">
            <span style="font-family: monospace">{{ currentTrace.trace_id }}</span>
          </el-descriptions-item>
          <el-descriptions-item label="跨度数">{{ currentTrace.span_count }}</el-descriptions-item>
          <el-descriptions-item label="总耗时">
            <span :class="getDurationClass(currentTrace.total_duration_μs)">
              {{ formatDuration(currentTrace.total_duration_μs) }}
            </span>
          </el-descriptions-item>
        </el-descriptions>
        
        <div class="span-tree-header">
          <span>调用链视图</span>
        </div>
        
        <div class="span-tree">
          <div
            v-for="(span, index) in flattenedSpans"
            :key="span.span_id"
            class="span-item"
            :style="{ paddingLeft: `${span.level * 30}px` }"
          >
            <div class="span-header">
              <span class="span-name">{{ span.name }}</span>
              <span class="span-service" v-if="span.attributes?.['service.name']">
                {{ span.attributes['service.name'] }}
              </span>
              <span class="span-duration" :class="getDurationClass(span.duration)">
                {{ formatDuration(span.duration) }}
              </span>
            </div>
            <div class="span-timeline">
              <div
                class="span-bar"
                :style="{
                  left: `${getSpanPercent(span, 'start')}%`,
                  width: `${getSpanPercent(span, 'width')}%`,
                  backgroundColor: getSpanColor(span)
                }"
              ></div>
            </div>
          </div>
        </div>
        
        <el-divider />
        
        <div class="span-detail">
          <h4>跨度详情</h4>
          <el-table :data="currentTrace.spans" size="small" max-height="300">
            <el-table-column prop="span_id" label="跨度ID" width="180">
              <template #default="{ row }">
                <span style="font-family: monospace; font-size: 12px">{{ row.span_id }}</span>
              </template>
            </el-table-column>
            <el-table-column prop="name" label="名称" min-width="150" />
            <el-table-column prop="kind" label="类型" width="100" />
            <el-table-column prop="duration" label="耗时" width="100">
              <template #default="{ row }">
                {{ formatDuration(row.duration) }}
              </template>
            </el-table-column>
            <el-table-column prop="status.code" label="状态" width="80">
              <template #default="{ row }">
                <el-tag :type="row.status?.code !== 0 ? 'danger' : 'success'" size="mini">
                  {{ row.status?.code === 0 ? 'OK' : 'ERROR' }}
                </el-tag>
              </template>
            </el-table-column>
          </el-table>
        </div>
      </div>
    </el-dialog>
    
    <!-- 空状态 -->
    <el-empty v-if="!loading && traces.length === 0" description="暂无追踪数据" style="margin-top: 100px" />
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import api from '@/api'

const loading = ref(false)
const traces = ref<any[]>([])
const services = ref<string[]>([])
const operations = ref<string[]>([])
const totalCount = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const showDetailDialog = ref(false)
const currentTrace = ref<any>(null)

const searchForm = reactive({
  service: '',
  operation: '',
  status: '',
  timeRange: [] as string[]
})

// 扁平化的跨度列表（用于时间线显示）
const flattenedSpans = computed(() => {
  if (!currentTrace.value || !currentTrace.value.spans) return []
  
  const spans = currentTrace.value.spans
  const spanMap = new Map(spans.map(s => [s.span_id, { ...s, level: 0 }]))
  
  // 计算层级
  spans.forEach(span => {
    if (span.parent_span_id && spanMap.has(span.parent_span_id)) {
      const parent = spanMap.get(span.parent_span_id)!
      const child = spanMap.get(span.span_id)!
      child.level = parent.level + 1
    }
  })
  
  // 按开始时间排序
  return Array.from(spanMap.values()).sort((a, b) => 
    new Date(a.start_time).getTime() - new Date(b.start_time).getTime()
  )
})

// 获取服务列表
const fetchServices = async () => {
  try {
    const response = await api.get('/traces/stats/services')
    if (response.data.success) {
      services.value = response.data.data.services || []
    }
  } catch (error) {
    console.error('获取服务列表失败:', error)
  }
}

// 获取追踪列表
const fetchTraces = async () => {
  loading.value = true
  try {
    const params: any = {
      limit: pageSize.value,
      offset: (currentPage.value - 1) * pageSize.value
    }
    
    if (searchForm.service) {
      params.service = searchForm.service
    }
    if (searchForm.operation) {
      params.operation = searchForm.operation
    }
    if (searchForm.status) {
      params.status = searchForm.status
    }
    if (searchForm.timeRange && searchForm.timeRange.length === 2) {
      params.start_time = searchForm.timeRange[0]
      params.end_time = searchForm.timeRange[1]
    }
    
    const response = await api.get('/traces', { params })
    if (response.data.success) {
      traces.value = response.data.data.traces || []
      totalCount.value = response.data.data.total_count || 0
    }
  } catch (error) {
    console.error('获取追踪列表失败:', error)
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  currentPage.value = 1
  fetchTraces()
}

// 重置
const handleReset = () => {
  searchForm.service = ''
  searchForm.operation = ''
  searchForm.status = ''
  searchForm.timeRange = []
  currentPage.value = 1
  fetchTraces()
}

// 分页变化
const handleSizeChange = (val: number) => {
  pageSize.value = val
  fetchTraces()
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
  fetchTraces()
}

// 行点击
const handleRowClick = (row: any) => {
  currentTrace.value = row
  showDetailDialog.value = true
}

// 获取行类名
const getRowClassName = ({ row }: { row: any }) => {
  const hasError = row.spans?.some((s: any) => s.status?.code !== 0)
  if (hasError) return 'error-row'
  return ''
}

// 获取状态类型
const getStatusType = (row: any) => {
  const hasError = row.spans?.some((s: any) => s.status?.code !== 0)
  return hasError ? 'danger' : 'success'
}

const getStatusText = (row: any) => {
  const hasError = row.spans?.some((s: any) => s.status?.code !== 0)
  return hasError ? '错误' : '正常'
}

// 获取耗时样式类
const getDurationClass = (duration: number) => {
  if (!duration) return ''
  if (duration > 5_000_000) return 'duration-slow' // > 5秒
  if (duration > 1_000_000) return 'duration-medium' // > 1秒
  return 'duration-fast'
}

// 获取跨度颜色
const getSpanColor = (span: any) => {
  if (span.status?.code !== 0) return '#F56C6C'
  const colors = ['#409EFF', '#67C23A', '#E6A23C', '#909399', '#0693C0']
  return colors[span.level % colors.length]
}

// 计算跨度在时间线上的位置
const getSpanPercent = (span: any, type: 'start' | 'width') => {
  if (!currentTrace.value) return 0
  
  const spans = flattenedSpans.value
  if (spans.length === 0) return 0
  
  const allStartTimes = spans.map(s => new Date(s.start_time).getTime())
  const allEndTimes = spans.map(s => {
    const start = new Date(s.start_time).getTime()
    return start + (s.duration || 0)
  })
  
  const minTime = Math.min(...allStartTimes)
  const maxTime = Math.max(...allEndTimes)
  const totalDuration = maxTime - minTime
  
  if (totalDuration === 0) return type === 'start' ? 0 : 100
  
  const spanStart = new Date(span.start_time).getTime()
  const spanEnd = spanStart + (span.duration || 0)
  
  if (type === 'start') {
    return ((spanStart - minTime) / totalDuration) * 100
  } else {
    return ((spanEnd - spanStart) / totalDuration) * 100
  }
}

// 格式化持续时间
const formatDuration = (duration: number) => {
  if (!duration) return '-'
  if (duration < 1000) return `${duration}μs`
  if (duration < 1_000_000) return `${(duration / 1000).toFixed(2)}ms`
  return `${(duration / 1_000_000).toFixed(2)}s`
}

// 格式化时间
const formatTime = (time: string) => {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}

onMounted(() => {
  fetchServices()
  fetchTraces()
})
</script>

<style scoped>
.traces-container {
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

.filter-card {
  margin-bottom: 20px;
}

.table-card {
  margin-bottom: 20px;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  padding: 20px 0;
}

:deep(.error-row) {
  background-color: #fef0f0 !important;
}

.trace-detail {
  font-size: 14px;
}

.span-tree-header {
  margin: 20px 0 10px;
  font-weight: bold;
  color: #303133;
}

.span-tree {
  border: 1px solid #EBEEF5;
  border-radius: 4px;
  overflow: hidden;
}

.span-item {
  border-bottom: 1px solid #EBEEF5;
  padding: 10px 15px;
}

.span-item:last-child {
  border-bottom: none;
}

.span-header {
  display: flex;
  align-items: center;
  margin-bottom: 5px;
}

.span-name {
  font-weight: 500;
  color: #303133;
  margin-right: 10px;
}

.span-service {
  color: #909399;
  font-size: 12px;
  margin-right: auto;
}

.span-duration {
  font-family: monospace;
  font-size: 12px;
}

.span-timeline {
  position: relative;
  height: 16px;
  background-color: #F5F7FA;
  border-radius: 8px;
  overflow: hidden;
}

.span-bar {
  position: absolute;
  top: 2px;
  bottom: 2px;
  border-radius: 6px;
}

.duration-fast {
  color: #67C23A;
}

.duration-medium {
  color: #E6A23C;
}

.duration-slow {
  color: #F56C6C;
  font-weight: bold;
}

.span-detail {
  margin-top: 20px;
}

.span-detail h4 {
  margin-bottom: 15px;
  color: #303133;
}
</style>
