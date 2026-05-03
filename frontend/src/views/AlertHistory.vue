<template>
  <div class="alert-history-container">
    <div class="page-header">
      <h2>警报历史</h2>
      <el-button type="primary" @click="handleSearch">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>
    
    <!-- 搜索过滤 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="searchForm">
        <el-form-item label="严重程度">
          <el-select v-model="searchForm.severity" placeholder="全部" clearable>
            <el-option label="Critical" value="critical" />
            <el-option label="Error" value="error" />
            <el-option label="Warning" value="warning" />
            <el-option label="Info" value="info" />
          </el-select>
        </el-form-item>
        <el-form-item label="状态">
          <el-select v-model="searchForm.status" placeholder="全部" clearable>
            <el-option label="触发中" value="firing" />
            <el-option label="已解决" value="resolved" />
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
    
    <!-- 统计卡片 -->
    <el-row :gutter="20" class="stats-row">
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon critical">
              <el-icon :size="24" color="#fff"><WarningFilled /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.critical }}</div>
              <div class="stat-title">Critical</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon error">
              <el-icon :size="24" color="#fff"><CircleCloseFilled /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.error }}</div>
              <div class="stat-title">Error</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon warning">
              <el-icon :size="24" color="#fff"><InfoFilled /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.warning }}</div>
              <div class="stat-title">Warning</div>
            </div>
          </div>
        </el-card>
      </el-col>
      <el-col :span="6">
        <el-card class="stat-card">
          <div class="stat-content">
            <div class="stat-icon firing">
              <el-icon :size="24" color="#fff"><BellFilled /></el-icon>
            </div>
            <div class="stat-info">
              <div class="stat-value">{{ stats.firing }}</div>
              <div class="stat-title">触发中</div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>
    
    <!-- 历史列表 -->
    <el-card class="table-card">
      <el-table
        :data="historyList"
        v-loading="loading"
        style="width: 100%"
        :row-class-name="getRowClassName"
      >
        <el-table-column prop="created_at" label="时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column prop="title" label="标题" min-width="200" />
        <el-table-column prop="message" label="消息" min-width="300" show-overflow-tooltip />
        <el-table-column prop="severity" label="级别" width="100">
          <template #default="{ row }">
            <el-tag :type="getSeverityType(row.severity)" size="small">
              {{ row.severity?.toUpperCase() }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ row.status === 'firing' ? '触发中' : '已解决' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="持续时间" width="120">
          <template #default="{ row }">
            {{ getDuration(row) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button
              v-if="row.status === 'firing'"
              type="success"
              link
              @click="handleResolve(row)"
            >
              解决
            </el-button>
            <el-button type="primary" link @click="handleViewDetail(row)">详情</el-button>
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
    
    <!-- 详情对话框 -->
    <el-dialog v-model="showDetailDialog" title="警报详情" width="600px">
      <el-descriptions :column="1" border v-if="currentAlert">
        <el-descriptions-item label="ID">{{ currentAlert.id }}</el-descriptions-item>
        <el-descriptions-item label="规则ID">{{ currentAlert.rule_id }}</el-descriptions-item>
        <el-descriptions-item label="标题">{{ currentAlert.title }}</el-descriptions-item>
        <el-descriptions-item label="严重程度">
          <el-tag :type="getSeverityType(currentAlert.severity)" size="small">
            {{ currentAlert.severity?.toUpperCase() }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusType(currentAlert.status)" size="small">
            {{ currentAlert.status === 'firing' ? '触发中' : '已解决' }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="消息">
          <div style="white-space: pre-wrap">{{ currentAlert.message }}</div>
        </el-descriptions-item>
        <el-descriptions-item label="开始时间">{{ formatTime(currentAlert.starts_at) }}</el-descriptions-item>
        <el-descriptions-item label="结束时间">{{ formatTime(currentAlert.ends_at) || '-' }}</el-descriptions-item>
        <el-descriptions-item label="持续时间">{{ getDuration(currentAlert) }}</el-descriptions-item>
        <el-descriptions-item label="标签" v-if="currentAlert.labels && Object.keys(currentAlert.labels).length > 0">
          <el-tag
            v-for="(value, key) in currentAlert.labels"
            :key="key"
            size="small"
            style="margin-right: 8px; margin-bottom: 4px"
          >
            {{ key }}: {{ value }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="注解" v-if="currentAlert.annotations && Object.keys(currentAlert.annotations).length > 0">
          <el-descriptions :column="1" border size="small">
            <el-descriptions-item
              v-for="(value, key) in currentAlert.annotations"
              :key="key"
              :label="key"
            >
              {{ value }}
            </el-descriptions-item>
          </el-descriptions>
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, computed, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import {
  Refresh, WarningFilled, CircleCloseFilled, InfoFilled, BellFilled
} from '@element-plus/icons-vue'
import api from '@/api'

const loading = ref(false)
const historyList = ref<any[]>([])
const totalCount = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const showDetailDialog = ref(false)
const currentAlert = ref<any>(null)

const searchForm = reactive({
  severity: '',
  status: '',
  timeRange: [] as string[]
})

const stats = computed(() => {
  const result = { critical: 0, error: 0, warning: 0, firing: 0 }
  
  historyList.value.forEach(item => {
    const severity = item.severity?.toLowerCase()
    if (severity === 'critical') result.critical++
    if (severity === 'error') result.error++
    if (severity === 'warning') result.warning++
    if (item.status === 'firing') result.firing++
  })
  
  return result
})

// 获取历史列表
const fetchHistory = async () => {
  loading.value = true
  try {
    const params: any = {
      limit: pageSize.value,
      offset: (currentPage.value - 1) * pageSize.value
    }
    
    if (searchForm.severity) {
      params.severity = searchForm.severity
    }
    if (searchForm.status) {
      params.status = searchForm.status
    }
    if (searchForm.timeRange && searchForm.timeRange.length === 2) {
      params.start_time = searchForm.timeRange[0]
      params.end_time = searchForm.timeRange[1]
    }
    
    const response = await api.get('/alerts/history', { params })
    if (response.data.success) {
      historyList.value = response.data.data.histories || []
      totalCount.value = response.data.data.total_count || 0
    }
  } catch (error) {
    console.error('获取警报历史失败:', error)
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  currentPage.value = 1
  fetchHistory()
}

// 重置
const handleReset = () => {
  searchForm.severity = ''
  searchForm.status = ''
  searchForm.timeRange = []
  currentPage.value = 1
  fetchHistory()
}

// 解决警报
const handleResolve = async (row: any) => {
  try {
    await api.post(`/alerts/history/${row.id}/resolve`)
    ElMessage.success('已标记为已解决')
    fetchHistory()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

// 查看详情
const handleViewDetail = (row: any) => {
  currentAlert.value = row
  showDetailDialog.value = true
}

// 分页变化
const handleSizeChange = (val: number) => {
  pageSize.value = val
  fetchHistory()
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
  fetchHistory()
}

// 获取行类名
const getRowClassName = ({ row }: { row: any }) => {
  if (row.status === 'firing') {
    const severity = row.severity?.toLowerCase()
    if (severity === 'critical' || severity === 'error') {
      return 'error-row'
    }
    if (severity === 'warning') {
      return 'warning-row'
    }
  }
  return ''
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

// 获取状态类型
const getStatusType = (status: string) => {
  return status === 'firing' ? 'danger' : 'success'
}

// 获取持续时间
const getDuration = (row: any) => {
  if (!row.starts_at) return '-'
  
  const start = new Date(row.starts_at).getTime()
  const end = row.ends_at ? new Date(row.ends_at).getTime() : Date.now()
  const duration = end - start
  
  if (duration < 1000) return `${duration}ms`
  if (duration < 60000) return `${Math.floor(duration / 1000)}秒`
  if (duration < 3600000) return `${Math.floor(duration / 60000)}分${Math.floor((duration % 60000) / 1000)}秒`
  return `${Math.floor(duration / 3600000)}小时${Math.floor((duration % 3600000) / 60000)}分`
}

// 格式化时间
const formatTime = (time: string) => {
  if (!time) return ''
  return new Date(time).toLocaleString('zh-CN')
}

onMounted(() => {
  fetchHistory()
})
</script>

<style scoped>
.alert-history-container {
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

.stats-row {
  margin-bottom: 20px;
}

.stat-card {
  cursor: pointer;
}

.stat-content {
  display: flex;
  align-items: center;
}

.stat-icon {
  width: 48px;
  height: 48px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin-right: 12px;
}

.stat-icon.critical {
  background-color: #C03636;
}

.stat-icon.error {
  background-color: #F56C6C;
}

.stat-icon.warning {
  background-color: #E6A23C;
}

.stat-icon.firing {
  background-color: #409EFF;
}

.stat-info {
  flex: 1;
}

.stat-value {
  font-size: 24px;
  font-weight: bold;
  color: #303133;
  line-height: 1.2;
}

.stat-title {
  font-size: 14px;
  color: #909399;
  margin-top: 4px;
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

:deep(.warning-row) {
  background-color: #fdf6ec !important;
}
</style>
