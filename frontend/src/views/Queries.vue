<template>
  <div class="queries-container">
    <div class="page-header">
      <h2>SQL 查询</h2>
      <el-button type="primary" @click="handleExecute" :loading="executing">
        <el-icon><Right /></el-icon>
        执行查询
      </el-button>
    </div>
    
    <el-row :gutter="20">
      <!-- 左侧：查询编辑器 -->
      <el-col :span="10">
        <el-card class="query-card">
          <template #header>
            <div class="card-header">
              <span>查询编辑器</span>
              <div class="header-actions">
                <el-button type="text" size="small" @click="handleClear">
                  <el-icon><Delete /></el-icon>
                  清空
                </el-button>
                <el-button type="text" size="small" @click="handleFormat">
                  <el-icon><DocumentCopy /></el-icon>
                  格式化
                </el-button>
              </div>
            </div>
          </template>
          
          <div class="query-editor">
            <el-input
              v-model="queryForm.query"
              type="textarea"
              :rows="15"
              placeholder="请输入 SQL 查询语句..."
              class="sql-input"
            />
          </div>
          
          <el-divider />
          
          <!-- 查询参数 -->
          <div class="query-params">
            <h4>查询参数</h4>
            <el-form :inline="true" :model="queryForm">
              <el-form-item label="限制数量">
                <el-input-number v-model="queryForm.limit" :min="1" :max="10000" />
              </el-form-item>
              <el-form-item label="超时时间">
                <el-input-number v-model="queryForm.timeout" :min="1" :max="300" />
                <span style="margin-left: 4px">秒</span>
              </el-form-item>
            </el-form>
          </div>
        </el-card>
        
        <!-- 可用表列表 -->
        <el-card class="tables-card" style="margin-top: 20px">
          <template #header>
            <span>可用表列表</span>
          </template>
          <el-table :data="availableTables" style="width: 100%" size="small">
            <el-table-column prop="name" label="表名" width="150">
              <template #default="{ row }">
                <el-button type="text" @click="insertTableName(row.name)">
                  {{ row.name }}
                </el-button>
              </template>
            </el-table-column>
            <el-table-column prop="data_source" label="数据源" width="100">
              <template #default="{ row }">
                <el-tag size="mini">{{ row.data_source }}</el-tag>
              </template>
            </el-table-column>
            <el-table-column prop="description" label="描述" show-overflow-tooltip />
          </el-table>
        </el-card>
        
        <!-- 示例查询 -->
        <el-card class="examples-card" style="margin-top: 20px">
          <template #header>
            <span>示例查询</span>
          </template>
          <div class="examples-list">
            <div
              v-for="(example, index) in exampleQueries"
              :key="index"
              class="example-item"
              @click="useExample(example)"
            >
              <div class="example-title">{{ example.title }}</div>
              <div class="example-sql">{{ example.query }}</div>
            </div>
          </div>
        </el-card>
      </el-col>
      
      <!-- 右侧：查询结果 -->
      <el-col :span="14">
        <el-card class="result-card">
          <template #header>
            <div class="card-header">
              <span>查询结果</span>
              <div class="result-info" v-if="queryResult">
                <el-tag type="info" size="small">
                  共 {{ queryResult.row_count }} 行
                </el-tag>
                <el-tag type="success" size="small">
                  耗时 {{ queryResult.execution_time_seconds?.toFixed(3) }} 秒
                </el-tag>
                <el-button type="text" size="small" @click="handleExport">
                  <el-icon><Download /></el-icon>
                  导出
                </el-button>
              </div>
            </div>
          </template>
          
          <!-- 空状态 -->
          <el-empty
            v-if="!queryResult && !executing"
            description="请输入 SQL 查询并点击执行"
            style="margin-top: 80px"
          />
          
          <!-- 加载状态 -->
          <div v-else-if="executing" class="loading-container">
            <el-icon class="loading-icon" :size="48"><Loading /></el-icon>
            <div class="loading-text">正在执行查询...</div>
          </div>
          
          <!-- 查询结果 -->
          <div v-else class="result-container">
            <el-table
              :data="queryResult.rows"
              style="width: 100%"
              max-height="500"
              border
              v-loading="executing"
            >
              <el-table-column
                v-for="(column, index) in queryResult.columns"
                :key="index"
                :prop="index.toString()"
                :label="column"
                min-width="120"
                show-overflow-tooltip
              >
                <template #default="{ row }">
                  {{ formatValue(row[index]) }}
                </template>
              </el-table-column>
            </el-table>
          </div>
        </el-card>
        
        <!-- 查询历史 -->
        <el-card class="history-card" style="margin-top: 20px">
          <template #header>
            <div class="card-header">
              <span>查询历史</span>
              <el-button type="text" size="small" @click="fetchHistory">
                <el-icon><Refresh /></el-icon>
                刷新
              </el-button>
            </div>
          </template>
          <el-table
            :data="queryHistory"
            style="width: 100%"
            size="small"
            max-height="250"
          >
            <el-table-column prop="query" label="查询语句" min-width="300" show-overflow-tooltip>
              <template #default="{ row }">
                <el-button type="text" @click="useHistory(row)">
                  {{ row.query }}
                </el-button>
              </template>
            </el-table-column>
            <el-table-column prop="row_count" label="行数" width="80" align="center" />
            <el-table-column prop="execution_time" label="耗时" width="100" align="center">
              <template #default="{ row }">
                {{ row.execution_time?.toFixed(3) }}s
              </template>
            </el-table-column>
            <el-table-column prop="timestamp" label="时间" width="180">
              <template #default="{ row }">
                {{ formatTime(row.timestamp) }}
              </template>
            </el-table-column>
          </el-table>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import {
  Right, Delete, DocumentCopy, Download, Refresh, Loading
} from '@element-plus/icons-vue'
import api from '@/api'

const executing = ref(false)
const queryResult = ref<any>(null)
const queryHistory = ref<any[]>([])
const availableTables = ref<any[]>([])

const queryForm = reactive({
  query: '',
  parameters: {} as Record<string, any>,
  limit: 1000,
  timeout: 30
})

// 示例查询
const exampleQueries = [
  {
    title: '查询最近100条错误日志',
    query: "SELECT * FROM logs WHERE level = 'error' LIMIT 100"
  },
  {
    title: '查询日志级别分布',
    query: 'SELECT level, COUNT(*) as count FROM logs GROUP BY level'
  },
  {
    title: '查询CPU使用率指标',
    query: "SELECT * FROM metrics WHERE name = 'cpu_usage' ORDER BY timestamp DESC LIMIT 100"
  },
  {
    title: '查询活跃警报',
    query: "SELECT * FROM alert_history WHERE status = 'firing'"
  },
  {
    title: '查询最近追踪',
    query: 'SELECT * FROM traces ORDER BY start_time DESC LIMIT 50'
  }
]

// 获取可用表列表
const fetchTables = async () => {
  try {
    const response = await api.get('/queries/tables')
    if (response.data.success) {
      availableTables.value = response.data.data.tables || []
    }
  } catch (error) {
    console.error('获取表列表失败:', error)
  }
}

// 获取查询历史
const fetchHistory = async () => {
  try {
    const response = await api.get('/queries/history')
    if (response.data.success) {
      queryHistory.value = response.data.data.history || []
    }
  } catch (error) {
    console.error('获取查询历史失败:', error)
  }
}

// 执行查询
const handleExecute = async () => {
  if (!queryForm.query.trim()) {
    ElMessage.warning('请输入查询语句')
    return
  }
  
  executing.value = true
  queryResult.value = null
  
  try {
    const response = await api.post('/queries/execute', {
      query: queryForm.query,
      parameters: queryForm.parameters,
      limit: queryForm.limit,
      timeout: queryForm.timeout
    })
    
    if (response.data.success) {
      queryResult.value = response.data.data
      ElMessage.success('查询执行成功')
      
      // 刷新历史
      fetchHistory()
    }
  } catch (error: any) {
    ElMessage.error(error.response?.data?.detail || '查询执行失败')
  } finally {
    executing.value = false
  }
}

// 清空查询
const handleClear = () => {
  queryForm.query = ''
  queryResult.value = null
}

// 格式化查询（简化实现）
const handleFormat = () => {
  if (!queryForm.query.trim()) return
  
  // 简单的格式化：关键字大写
  let formatted = queryForm.query
    .replace(/\bSELECT\b/gi, 'SELECT')
    .replace(/\bFROM\b/gi, 'FROM')
    .replace(/\bWHERE\b/gi, 'WHERE')
    .replace(/\bGROUP BY\b/gi, 'GROUP BY')
    .replace(/\bORDER BY\b/gi, 'ORDER BY')
    .replace(/\bLIMIT\b/gi, 'LIMIT')
    .replace(/\bAND\b/gi, 'AND')
    .replace(/\bOR\b/gi, 'OR')
    .replace(/\bIN\b/gi, 'IN')
    .replace(/\bLIKE\b/gi, 'LIKE')
  
  queryForm.query = formatted
  ElMessage.info('已格式化')
}

// 插入表名
const insertTableName = (name: string) => {
  queryForm.query = queryForm.query ? `${queryForm.query} ${name}` : `SELECT * FROM ${name}`
}

// 使用示例查询
const useExample = (example: { title: string; query: string }) => {
  queryForm.query = example.query
}

// 使用历史查询
const useHistory = (history: any) => {
  queryForm.query = history.query
}

// 导出结果
const handleExport = () => {
  if (!queryResult.value || !queryResult.value.rows.length) {
    ElMessage.warning('没有数据可导出')
    return
  }
  
  // 生成 CSV
  const headers = queryResult.value.columns.join(',')
  const rows = queryResult.value.rows.map((row: any[]) => 
    row.map(val => `"${formatValue(val)}"`).join(',')
  )
  const csv = [headers, ...rows].join('\n')
  
  // 下载
  const blob = new Blob(['\ufeff' + csv], { type: 'text/csv;charset=utf-8' })
  const url = URL.createObjectURL(blob)
  const link = document.createElement('a')
  link.href = url
  link.download = `query_result_${new Date().getTime()}.csv`
  link.click()
  URL.revokeObjectURL(url)
  
  ElMessage.success('导出成功')
}

// 格式化值
const formatValue = (val: any) => {
  if (val === null || val === undefined) return ''
  if (typeof val === 'object') return JSON.stringify(val)
  return String(val)
}

// 格式化时间
const formatTime = (time: string) => {
  if (!time) return '-'
  return new Date(time).toLocaleString('zh-CN')
}

onMounted(() => {
  fetchTables()
  fetchHistory()
})
</script>

<style scoped>
.queries-container {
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

.card-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.header-actions {
  display: flex;
  gap: 8px;
}

.query-card, .tables-card, .examples-card, .result-card, .history-card {
  height: 100%;
}

.sql-input {
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 14px;
  line-height: 1.6;
}

.sql-input :deep(textarea) {
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 14px;
}

.query-params h4 {
  margin-bottom: 12px;
  color: #303133;
}

.examples-list {
  max-height: 300px;
  overflow-y: auto;
}

.example-item {
  padding: 12px;
  border-radius: 4px;
  cursor: pointer;
  transition: background-color 0.2s;
}

.example-item:hover {
  background-color: #F5F7FA;
}

.example-item + .example-item {
  border-top: 1px solid #EBEEF5;
}

.example-title {
  font-weight: 500;
  color: #303133;
  margin-bottom: 4px;
}

.example-sql {
  font-family: 'Consolas', 'Monaco', monospace;
  font-size: 12px;
  color: #606266;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.loading-container {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 0;
}

.loading-icon {
  animation: rotating 1s linear infinite;
  color: #409EFF;
}

@keyframes rotating {
  from {
    transform: rotate(0deg);
  }
  to {
    transform: rotate(360deg);
  }
}

.loading-text {
  margin-top: 16px;
  color: #909399;
}

.result-container {
  min-height: 400px;
}

.result-info {
  display: flex;
  align-items: center;
  gap: 8px;
}
</style>
