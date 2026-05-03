<template>
  <div class="logs-container">
    <div class="page-header">
      <h2>日志管理</h2>
      <el-button type="primary" @click="showCreateDialog = true">
        <el-icon><Plus /></el-icon>
        新增日志
      </el-button>
    </div>
    
    <!-- 搜索过滤 -->
    <el-card class="filter-card">
      <el-form :inline="true" :model="searchForm" class="search-form">
        <el-form-item label="级别">
          <el-select v-model="searchForm.level" placeholder="全部级别" clearable>
            <el-option label="DEBUG" value="debug" />
            <el-option label="INFO" value="info" />
            <el-option label="WARN" value="warning" />
            <el-option label="ERROR" value="error" />
            <el-option label="FATAL" value="critical" />
          </el-select>
        </el-form-item>
        <el-form-item label="来源">
          <el-input v-model="searchForm.source" placeholder="服务名称" clearable />
        </el-form-item>
        <el-form-item label="搜索">
          <el-input v-model="searchForm.search_text" placeholder="关键词搜索" clearable />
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
          <el-button type="primary" @click="handleSearch">
            <el-icon><Search /></el-icon>
            搜索
          </el-button>
          <el-button @click="handleReset">重置</el-button>
        </el-form-item>
      </el-form>
    </el-card>
    
    <!-- 日志列表 -->
    <el-card class="table-card">
      <el-table
        :data="logs"
        v-loading="loading"
        style="width: 100%"
        @row-click="handleRowClick"
        :row-class-name="getRowClassName"
      >
        <el-table-column prop="timestamp" label="时间" width="180">
          <template #default="{ row }">
            {{ formatTime(row.timestamp) }}
          </template>
        </el-table-column>
        <el-table-column prop="level" label="级别" width="100">
          <template #default="{ row }">
            <el-tag :type="getLevelType(row.level)" size="small">
              {{ row.level?.toUpperCase() }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="source" label="来源" width="150" />
        <el-table-column prop="message" label="消息" min-width="300" show-overflow-tooltip />
        <el-table-column prop="tags" label="标签" width="150">
          <template #default="{ row }">
            <div v-if="row.tags && row.tags.length > 0">
              <el-tag
                v-for="(tag, index) in row.tags.slice(0, 3)"
                :key="index"
                size="mini"
                style="margin-right: 4px; margin-bottom: 4px"
              >
                {{ tag }}
              </el-tag>
              <span v-if="row.tags.length > 3" style="font-size: 12px; color: #909399">
                +{{ row.tags.length - 3 }}
              </span>
            </div>
            <span v-else style="color: #c0c4cc">-</span>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click.stop="viewDetail(row)">详情</el-button>
          </template>
        </el-table-column>
      </el-table>
      
      <div class="pagination-container">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="totalCount"
          layout="total, sizes, prev, pager, next, jumper"
          @size-change="handleSizeChange"
          @current-change="handleCurrentChange"
        />
      </div>
    </el-card>
    
    <!-- 新增日志对话框 -->
    <el-dialog v-model="showCreateDialog" title="新增日志" width="600px">
      <el-form :model="createForm" :rules="createRules" ref="createFormRef" label-width="80px">
        <el-form-item label="级别" prop="level">
          <el-select v-model="createForm.level" placeholder="请选择级别" style="width: 100%">
            <el-option label="DEBUG" value="debug" />
            <el-option label="INFO" value="info" />
            <el-option label="WARN" value="warning" />
            <el-option label="ERROR" value="error" />
            <el-option label="FATAL" value="critical" />
          </el-select>
        </el-form-item>
        <el-form-item label="消息" prop="message">
          <el-input
            v-model="createForm.message"
            type="textarea"
            :rows="3"
            placeholder="请输入日志消息"
          />
        </el-form-item>
        <el-form-item label="来源" prop="source">
          <el-input v-model="createForm.source" placeholder="请输入来源，如：api-gateway" />
        </el-form-item>
        <el-form-item label="标签">
          <el-select
            v-model="createForm.tags"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="请输入标签，按回车确认"
            style="width: 100%"
          >
            <el-option
              v-for="tag in availableTags"
              :key="tag"
              :label="tag"
              :value="tag"
            />
          </el-select>
        </el-form-item>
        <el-form-item label="元数据">
          <el-input
            v-model="createForm.metadataStr"
            type="textarea"
            :rows="3"
            placeholder="请输入 JSON 格式的元数据"
          />
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="handleCreate">确定</el-button>
      </template>
    </el-dialog>
    
    <!-- 日志详情对话框 -->
    <el-dialog v-model="showDetailDialog" title="日志详情" width="700px">
      <el-descriptions :column="1" border v-if="currentLog">
        <el-descriptions-item label="ID">{{ currentLog.id }}</el-descriptions-item>
        <el-descriptions-item label="时间">{{ formatTime(currentLog.timestamp) }}</el-descriptions-item>
        <el-descriptions-item label="级别">
          <el-tag :type="getLevelType(currentLog.level)" size="small">
            {{ currentLog.level?.toUpperCase() }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="来源">{{ currentLog.source }}</el-descriptions-item>
        <el-descriptions-item label="消息">
          <div style="white-space: pre-wrap; word-break: break-all">
            {{ currentLog.message }}
          </div>
        </el-descriptions-item>
        <el-descriptions-item label="标签">
          <el-tag
            v-for="(tag, index) in currentLog.tags"
            :key="index"
            size="small"
            style="margin-right: 8px"
          >
            {{ tag }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="元数据" v-if="currentLog.metadata">
          <el-input
            :model-value="JSON.stringify(currentLog.metadata, null, 2)"
            type="textarea"
            :rows="5"
            readonly
          />
        </el-descriptions-item>
      </el-descriptions>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import { Plus, Search } from '@element-plus/icons-vue'
import api from '@/api'

const loading = ref(false)
const logs = ref<any[]>([])
const totalCount = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const showCreateDialog = ref(false)
const showDetailDialog = ref(false)
const currentLog = ref<any>(null)
const createFormRef = ref<FormInstance>()

const searchForm = reactive({
  level: '',
  source: '',
  search_text: '',
  timeRange: [] as string[]
})

const createForm = reactive({
  level: 'info',
  message: '',
  source: '',
  tags: [] as string[],
  metadataStr: ''
})

const createRules: FormRules = {
  level: [{ required: true, message: '请选择级别', trigger: 'change' }],
  message: [{ required: true, message: '请输入消息', trigger: 'blur' }],
  source: [{ required: true, message: '请输入来源', trigger: 'blur' }]
}

const availableTags = ['production', 'staging', 'development', 'api', 'web', 'database', 'cache', 'queue']

// 获取日志列表
const fetchLogs = async () => {
  loading.value = true
  try {
    const params: any = {
      limit: pageSize.value,
      offset: (currentPage.value - 1) * pageSize.value
    }
    
    if (searchForm.level) {
      params.level = searchForm.level
    }
    if (searchForm.source) {
      params.source = searchForm.source
    }
    if (searchForm.search_text) {
      params.search_text = searchForm.search_text
    }
    if (searchForm.timeRange && searchForm.timeRange.length === 2) {
      params.start_time = searchForm.timeRange[0]
      params.end_time = searchForm.timeRange[1]
    }
    
    const response = await api.get('/logs', { params })
    if (response.data.success) {
      logs.value = response.data.data.logs || []
      totalCount.value = response.data.data.total_count || 0
    }
  } catch (error) {
    console.error('获取日志失败:', error)
  } finally {
    loading.value = false
  }
}

// 搜索
const handleSearch = () => {
  currentPage.value = 1
  fetchLogs()
}

// 重置
const handleReset = () => {
  searchForm.level = ''
  searchForm.source = ''
  searchForm.search_text = ''
  searchForm.timeRange = []
  currentPage.value = 1
  fetchLogs()
}

// 分页变化
const handleSizeChange = (val: number) => {
  pageSize.value = val
  fetchLogs()
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
  fetchLogs()
}

// 创建日志
const handleCreate = async () => {
  if (!createFormRef.value) return
  
  await createFormRef.value.validate(async (valid) => {
    if (valid) {
      try {
        const logData: any = {
          level: createForm.level,
          message: createForm.message,
          source: createForm.source,
          tags: createForm.tags,
          metadata: {}
        }
        
        if (createForm.metadataStr) {
          try {
            logData.metadata = JSON.parse(createForm.metadataStr)
          } catch (e) {
            ElMessage.warning('元数据 JSON 格式错误，已忽略')
          }
        }
        
        await api.post('/logs', logData)
        ElMessage.success('创建成功')
        showCreateDialog.value = false
        createFormRef.value.resetFields()
        createForm.metadataStr = ''
        fetchLogs()
      } catch (error) {
        console.error('创建日志失败:', error)
      }
    }
  })
}

// 查看详情
const viewDetail = (row: any) => {
  currentLog.value = row
  showDetailDialog.value = true
}

const handleRowClick = (row: any) => {
  viewDetail(row)
}

// 获取级别类型
const getLevelType = (level: string) => {
  const typeMap: Record<string, string> = {
    'debug': 'info',
    'info': 'primary',
    'warning': 'warning',
    'warn': 'warning',
    'error': 'danger',
    'critical': 'danger',
    'fatal': 'danger'
  }
  return typeMap[level?.toLowerCase()] || 'info'
}

// 获取行类名
const getRowClassName = ({ row }: { row: any }) => {
  const level = row.level?.toLowerCase()
  if (level === 'error' || level === 'critical' || level === 'fatal') {
    return 'error-row'
  }
  if (level === 'warning' || level === 'warn') {
    return 'warning-row'
  }
  return ''
}

// 格式化时间
const formatTime = (time: string) => {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}

onMounted(() => {
  fetchLogs()
})
</script>

<style scoped>
.logs-container {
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

.search-form {
  flex-wrap: wrap;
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

:deep(.el-table__row:hover > td) {
  background-color: inherit !important;
}
</style>
