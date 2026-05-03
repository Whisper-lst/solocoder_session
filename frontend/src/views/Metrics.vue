<template>
  <div class="metrics-container">
    <div class="page-header">
      <h2>指标监控</h2>
      <el-button type="primary" @click="showCreateDialog = true">
        <el-icon><Plus /></el-icon>
        新增指标
      </el-button>
    </div>
    
    <!-- 指标名称选择 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="指标名称">
          <el-select
            v-model="searchForm.name"
            placeholder="选择指标"
            filterable
            clearable
            style="width: 300px"
            @change="handleMetricChange"
          >
            <el-option
              v-for="name in metricNames"
              :key="name"
              :label="name"
              :value="name"
            />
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
        </el-form-item>
      </el-form>
    </el-card>
    
    <!-- 指标图表 -->
    <el-row :gutter="20" v-if="currentMetricData.length > 0">
      <el-col :span="24">
        <el-card>
          <template #header>
            <div class="card-header">
              <span>{{ searchForm.name || '指标趋势' }}</span>
              <span class="metric-stats">
                最新值: <strong>{{ latestValue }}</strong> | 
                平均值: <strong>{{ avgValue }}</strong> | 
                最大值: <strong>{{ maxValue }}</strong> | 
                最小值: <strong>{{ minValue }}</strong>
              </span>
            </div>
          </template>
          <div ref="metricChartRef" class="chart-container"></div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- 指标列表 -->
    <el-card class="table-card" style="margin-top: 20px">
      <template #header>
        <span>指标数据列表</span>
      </template>
      <el-table :data="currentMetricData" v-loading="loading" style="width: 100%">
        <el-table-column prop="timestamp" label="时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.timestamp) }}
          </template>
        </el-table-column>
        <el-table-column prop="name" label="指标名称" width="200" />
        <el-table-column prop="value" label="值" width="120">
          <template #default="{ row }">
            <strong>{{ formatNumber(row.value) }}</strong>
          </template>
        </el-table-column>
        <el-table-column prop="labels" label="标签">
          <template #default="{ row }">
            <template v-if="row.labels && Object.keys(row.labels).length > 0">
              <el-tag
                v-for="(value, key) in row.labels"
                :key="key"
                size="small"
                style="margin-right: 8px"
              >
                {{ key }}: {{ value }}
              </el-tag>
            </template>
            <span v-else style="color: #c0c4cc">-</span>
          </template>
        </el-table-column>
      </el-table>
      
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="totalCount"
          layout="total, sizes, prev, pager, next"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>
    
    <!-- 新增指标对话框 -->
    <el-dialog v-model="showCreateDialog" title="新增指标" width="500px">
      <el-form :model="createForm" :rules="createRules" ref="createFormRef" label-width="100px">
        <el-form-item label="指标名称" prop="name">
          <el-input v-model="createForm.name" placeholder="如：requests_total" />
        </el-form-item>
        <el-form-item label="指标值" prop="value">
          <el-input-number v-model="createForm.value" :precision="2" :step="1" style="width: 100%" />
        </el-form-item>
        <el-form-item label="单位">
          <el-input v-model="createForm.unit" placeholder="如：ms, count, bytes" />
        </el-form-item>
        <el-form-item label="标签">
          <el-input
            v-model="createForm.labelsStr"
            type="textarea"
            :rows="2"
            placeholder="JSON 格式，如：{\"service\": \"api\", \"method\": \"GET\"}"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="handleCreate">确定</el-button>
      </template>
    </el-dialog>
    
    <!-- 空状态 -->
    <el-empty v-if="!loading && metricNames.length === 0" description="暂无指标数据" style="margin-top: 100px">
      <el-button type="primary" @click="showCreateDialog = true">新增第一个指标</el-button>
    </el-empty>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted, onUnmounted, nextTick, watch } from 'vue'
import { ElMessage, type FormInstance, type FormRules } from 'element-plus'
import * as echarts from 'echarts'
import { Plus } from '@element-plus/icons-vue'
import api from '@/api'

const loading = ref(false)
const metricNames = ref<string[]>([])
const currentMetricData = ref<any[]>([])
const totalCount = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const showCreateDialog = ref(false)
const createFormRef = ref<FormInstance>()
const metricChartRef = ref<HTMLElement>()
let metricChart: echarts.ECharts | null = null

const searchForm = reactive({
  name: '',
  timeRange: [] as string[]
})

const createForm = reactive({
  name: '',
  value: 0,
  unit: '',
  labelsStr: ''
})

const createRules: FormRules = {
  name: [{ required: true, message: '请输入指标名称', trigger: 'blur' }],
  value: [{ required: true, message: '请输入指标值', trigger: 'blur' }]
}

// 计算属性
const values = computed(() => currentMetricData.value.map(item => item.value))

const latestValue = computed(() => {
  if (values.value.length === 0) return '-'
  return formatNumber(values.value[0])
})

const avgValue = computed(() => {
  if (values.value.length === 0) return '-'
  const avg = values.value.reduce((a, b) => a + b, 0) / values.value.length
  return formatNumber(avg)
})

const maxValue = computed(() => {
  if (values.value.length === 0) return '-'
  return formatNumber(Math.max(...values.value))
})

const minValue = computed(() => {
  if (values.value.length === 0) return '-'
  return formatNumber(Math.min(...values.value))
})

// 获取指标名称列表
const fetchMetricNames = async () => {
  try {
    const response = await api.get('/metrics/names')
    if (response.data.success) {
      metricNames.value = response.data.data.names || []
    }
  } catch (error) {
    console.error('获取指标名称失败:', error)
  }
}

// 获取指标数据
const fetchMetrics = async () => {
  if (!searchForm.name) return
  
  loading.value = true
  try {
    const params: any = {
      name: searchForm.name,
      limit: pageSize.value,
      offset: (currentPage.value - 1) * pageSize.value
    }
    
    if (searchForm.timeRange && searchForm.timeRange.length === 2) {
      params.start_time = searchForm.timeRange[0]
      params.end_time = searchForm.timeRange[1]
    }
    
    const response = await api.get('/metrics', { params })
    if (response.data.success) {
      currentMetricData.value = response.data.data.metrics || []
      totalCount.value = response.data.data.total_count || 0
      
      // 更新图表
      nextTick(() => {
        updateChart()
      })
    }
  } catch (error) {
    console.error('获取指标数据失败:', error)
  } finally {
    loading.value = false
  }
}

// 更新图表
const updateChart = () => {
  if (!metricChartRef.value || currentMetricData.value.length === 0) return
  
  if (!metricChart) {
    metricChart = echarts.init(metricChartRef.value)
  }
  
  // 准备数据（按时间排序）
  const sortedData = [...currentMetricData.value].sort((a, b) => 
    new Date(a.timestamp).getTime() - new Date(b.timestamp).getTime()
  )
  
  const xData = sortedData.map(item => formatTime(item.timestamp))
  const yData = sortedData.map(item => item.value)
  
  const option: echarts.EChartsOption = {
    tooltip: {
      trigger: 'axis'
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
      data: xData,
      axisLabel: {
        rotate: 45,
        interval: Math.floor(xData.length / 8)
      }
    },
    yAxis: {
      type: 'value'
    },
    series: [
      {
        name: searchForm.name,
        type: 'line',
        smooth: true,
        areaStyle: {
          color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
            { offset: 0, color: 'rgba(64, 158, 255, 0.3)' },
            { offset: 1, color: 'rgba(64, 158, 255, 0.05)' }
          ])
        },
        lineStyle: {
          color: '#409EFF',
          width: 2
        },
        itemStyle: {
          color: '#409EFF'
        },
        data: yData
      }
    ]
  }
  
  metricChart.setOption(option, true)
}

// 指标名称变化
const handleMetricChange = () => {
  currentPage.value = 1
  fetchMetrics()
}

// 搜索
const handleSearch = () => {
  if (!searchForm.name) {
    ElMessage.warning('请选择指标名称')
    return
  }
  currentPage.value = 1
  fetchMetrics()
}

// 分页变化
const handleSizeChange = (val: number) => {
  pageSize.value = val
  fetchMetrics()
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
  fetchMetrics()
}

// 创建指标
const handleCreate = async () => {
  if (!createFormRef.value) return
  
  await createFormRef.value.validate(async (valid) => {
    if (valid) {
      try {
        const metricData: any = {
          name: createForm.name,
          value: createForm.value
        }
        
        if (createForm.unit) {
          metricData.unit = createForm.unit
        }
        
        if (createForm.labelsStr) {
          try {
            metricData.labels = JSON.parse(createForm.labelsStr)
          } catch (e) {
            ElMessage.warning('标签 JSON 格式错误，已忽略')
          }
        }
        
        await api.post('/metrics', metricData)
        ElMessage.success('创建成功')
        showCreateDialog.value = false
        createFormRef.value.resetFields()
        createForm.labelsStr = ''
        
        // 刷新数据
        fetchMetricNames()
        if (searchForm.name === createForm.name) {
          fetchMetrics()
        }
      } catch (error) {
        console.error('创建指标失败:', error)
      }
    }
  })
}

// 格式化数字
const formatNumber = (num: number) => {
  if (num === null || num === undefined) return '-'
  if (Number.isInteger(num)) return num.toString()
  return num.toFixed(2)
}

// 格式化时间
const formatTime = (time: string) => {
  if (!time) return '-'
  const date = new Date(time)
  return date.toLocaleTimeString('zh-CN', { hour: '2-digit', minute: '2-digit', second: '2-digit' })
}

// 窗口大小变化
const handleResize = () => {
  metricChart?.resize()
}

onMounted(() => {
  fetchMetricNames()
  window.addEventListener('resize', handleResize)
})

onUnmounted(() => {
  metricChart?.dispose()
  window.removeEventListener('resize', handleResize)
})
</script>

<style scoped>
.metrics-container {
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

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.metric-stats {
  font-size: 14px;
  color: #606266;
}

.metric-stats strong {
  color: #409EFF;
  margin: 0 4px;
}

.chart-container {
  width: 100%;
  height: 350px;
}

.table-card {
  margin-bottom: 20px;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  padding: 20px 0;
}
</style>
