<template>
  <div class="alert-rules-container">
    <div class="page-header">
      <h2>警报规则</h2>
      <el-button type="primary" @click="showCreateDialog = true">
        <el-icon><Plus /></el-icon>
        新建规则
      </el-button>
    </div>
    
    <!-- 规则列表 -->
    <el-card class="table-card">
      <el-table :data="rules" v-loading="loading" style="width: 100%">
        <el-table-column prop="name" label="规则名称" min-width="200" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column prop="severity" label="级别" width="100">
          <template #default="{ row }">
            <el-tag :type="getSeverityType(row.severity)" size="small">
              {{ row.severity }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="enabled" label="状态" width="80">
          <template #default="{ row }">
            <el-switch
              v-model="row.enabled"
              active-text="启用"
              inactive-text="禁用"
              @change="handleToggleEnabled(row)"
            />
          </template>
        </el-table-column>
        <el-table-column prop="check_interval" label="检查间隔" width="100">
          <template #default="{ row }">
            {{ row.check_interval }}秒
          </template>
        </el-table-column>
        <el-table-column prop="last_check" label="上次检查" width="180">
          <template #default="{ row }">
            {{ formatTime(row.last_check) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150" fixed="right">
          <template #default="{ row }">
            <el-button type="primary" link @click="handleEdit(row)">编辑</el-button>
            <el-button type="danger" link @click="handleDelete(row)">删除</el-button>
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
    
    <!-- 创建/编辑规则对话框 -->
    <el-dialog
      v-model="showCreateDialog"
      :title="isEdit ? '编辑规则' : '新建规则'"
      width="700px"
    >
      <el-form :model="formData" :rules="formRules" ref="formRef" label-width="120px">
        <el-form-item label="规则名称" prop="name">
          <el-input v-model="formData.name" placeholder="请输入规则名称" />
        </el-form-item>
        <el-form-item label="描述">
          <el-input
            v-model="formData.description"
            type="textarea"
            :rows="2"
            placeholder="请输入规则描述"
          />
        </el-form-item>
        <el-form-item label="查询语句" prop="query">
          <el-input
            v-model="formData.query"
            type="textarea"
            :rows="3"
            placeholder="请输入 SQL 查询语句，如：SELECT value FROM metrics WHERE name = 'cpu_usage'"
          />
          <div class="form-tip">
            查询结果将用于评估触发条件
          </div>
        </el-form-item>
        <el-form-item label="触发条件" prop="condition">
          <el-card class="condition-card">
            <el-form :inline="true" model="conditionForm">
              <el-form-item label="类型">
                <el-select v-model="conditionForm.type" placeholder="选择类型" style="width: 120px">
                  <el-option label="阈值" value="threshold" />
                  <el-option label="计数" value="count" />
                </el-select>
              </el-form-item>
              <el-form-item label="操作符">
                <el-select v-model="conditionForm.operator" placeholder="操作符" style="width: 100px">
                  <el-option label=">" value=">" />
                  <el-option label=">=" value=">=" />
                  <el-option label="<" value="<" />
                  <el-option label="<=" value="<=" />
                  <el-option label="==" value="==" />
                  <el-option label="!=" value="!=" />
                </el-select>
              </el-form-item>
              <el-form-item label="阈值">
                <el-input-number v-model="conditionForm.value" :precision="2" style="width: 120px" />
              </el-form-item>
            </el-form>
          </el-card>
        </el-form-item>
        <el-form-item label="严重程度" prop="severity">
          <el-select v-model="formData.severity" placeholder="选择严重程度" style="width: 150px">
            <el-option label="Critical" value="critical">
              <span style="display: flex; align-items: center">
                <el-tag type="danger" size="small" style="margin-right: 8px">Critical</el-tag>
                严重
              </span>
            </el-option>
            <el-option label="Error" value="error">
              <span style="display: flex; align-items: center">
                <el-tag type="danger" size="small" style="margin-right: 8px">Error</el-tag>
                错误
              </span>
            </el-option>
            <el-option label="Warning" value="warning">
              <span style="display: flex; align-items: center">
                <el-tag type="warning" size="small" style="margin-right: 8px">Warning</el-tag>
                警告
              </span>
            </el-option>
            <el-option label="Info" value="info">
              <span style="display: flex; align-items: center">
                <el-tag type="info" size="small" style="margin-right: 8px">Info</el-tag>
                信息
              </span>
            </el-option>
          </el-select>
        </el-form-item>
        <el-form-item label="检查间隔" prop="check_interval">
          <el-input-number
            v-model="formData.check_interval"
            :min="10"
            :max="86400"
            :step="10"
            style="width: 150px"
          />
          <span style="margin-left: 8px; color: #909399">秒</span>
        </el-form-item>
        <el-form-item label="通知渠道">
          <el-select
            v-model="formData.notification_channels"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="选择通知渠道"
            style="width: 100%"
          >
            <el-option label="邮件通知" value="email" />
            <el-option label="Webhook" value="webhook" />
            <el-option label="Slack" value="slack" />
            <el-option label="钉钉" value="dingtalk" />
            <el-option label="企业微信" value="wechat" />
          </el-select>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="showCreateDialog = false">取消</el-button>
        <el-button type="primary" @click="handleSubmit">确定</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox, type FormInstance, type FormRules } from 'element-plus'
import { Plus } from '@element-plus/icons-vue'
import api from '@/api'

const loading = ref(false)
const rules = ref<any[]>([])
const totalCount = ref(0)
const currentPage = ref(1)
const pageSize = ref(20)
const showCreateDialog = ref(false)
const isEdit = ref(false)
const editId = ref<number | null>(null)
const formRef = ref<FormInstance>()

const formData = reactive({
  name: '',
  description: '',
  query: '',
  condition: {} as any,
  severity: 'warning',
  enabled: true,
  check_interval: 60,
  notification_channels: [] as string[]
})

const conditionForm = reactive({
  type: 'threshold',
  operator: '>',
  value: 0
})

const formRules: FormRules = {
  name: [{ required: true, message: '请输入规则名称', trigger: 'blur' }],
  query: [{ required: true, message: '请输入查询语句', trigger: 'blur' }],
  severity: [{ required: true, message: '请选择严重程度', trigger: 'change' }],
  check_interval: [{ required: true, message: '请输入检查间隔', trigger: 'blur' }]
}

// 监听条件表单变化，同步到 formData
watch(
  () => [conditionForm.type, conditionForm.operator, conditionForm.value],
  () => {
    formData.condition = {
      type: conditionForm.type,
      operator: conditionForm.operator,
      value: conditionForm.value
    }
  },
  { deep: true }
)

// 获取规则列表
const fetchRules = async () => {
  loading.value = true
  try {
    const response = await api.get('/alerts/rules')
    if (response.data.success) {
      rules.value = response.data.data.rules || []
      totalCount.value = response.data.data.total || 0
    }
  } catch (error) {
    console.error('获取规则列表失败:', error)
  } finally {
    loading.value = false
  }
}

// 启用/禁用切换
const handleToggleEnabled = async (row: any) => {
  try {
    await api.put(`/alerts/rules/${row.id}`, { enabled: row.enabled })
    ElMessage.success(row.enabled ? '已启用' : '已禁用')
  } catch (error) {
    // 恢复状态
    row.enabled = !row.enabled
    ElMessage.error('操作失败')
  }
}

// 编辑
const handleEdit = (row: any) => {
  isEdit.value = true
  editId.value = row.id
  
  // 填充表单
  formData.name = row.name
  formData.description = row.description || ''
  formData.query = row.query
  formData.severity = row.severity
  formData.enabled = row.enabled
  formData.check_interval = row.check_interval
  formData.notification_channels = row.notification_channels || []
  
  // 填充条件表单
  if (row.condition) {
    conditionForm.type = row.condition.type || 'threshold'
    conditionForm.operator = row.condition.operator || '>'
    conditionForm.value = row.condition.value || 0
  }
  
  showCreateDialog.value = true
}

// 删除
const handleDelete = (row: any) => {
  ElMessageBox.confirm(
    `确定要删除规则"${row.name}"吗？`,
    '确认删除',
    {
      confirmButtonText: '确定',
      cancelButtonText: '取消',
      type: 'warning'
    }
  ).then(async () => {
    try {
      await api.delete(`/alerts/rules/${row.id}`)
      ElMessage.success('删除成功')
      fetchRules()
    } catch (error) {
      ElMessage.error('删除失败')
    }
  }).catch(() => {
    // 取消删除
  })
}

// 提交表单
const handleSubmit = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (valid) {
      try {
        const data = {
          name: formData.name,
          description: formData.description,
          query: formData.query,
          condition: formData.condition,
          severity: formData.severity,
          enabled: formData.enabled,
          check_interval: formData.check_interval,
          notification_channels: formData.notification_channels.map(channel => ({
            type: channel
          }))
        }
        
        if (isEdit.value && editId.value) {
          await api.put(`/alerts/rules/${editId.value}`, data)
          ElMessage.success('更新成功')
        } else {
          await api.post('/alerts/rules', data)
          ElMessage.success('创建成功')
        }
        
        showCreateDialog.value = false
        resetForm()
        fetchRules()
      } catch (error) {
        ElMessage.error(isEdit.value ? '更新失败' : '创建失败')
      }
    }
  })
}

// 重置表单
const resetForm = () => {
  formData.name = ''
  formData.description = ''
  formData.query = ''
  formData.condition = {}
  formData.severity = 'warning'
  formData.enabled = true
  formData.check_interval = 60
  formData.notification_channels = []
  
  conditionForm.type = 'threshold'
  conditionForm.operator = '>'
  conditionForm.value = 0
  
  isEdit.value = false
  editId.value = null
}

// 分页变化
const handleSizeChange = (val: number) => {
  pageSize.value = val
  fetchRules()
}

const handleCurrentChange = (val: number) => {
  currentPage.value = val
  fetchRules()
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

onMounted(() => {
  fetchRules()
})
</script>

<style scoped>
.alert-rules-container {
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

.table-card {
  margin-bottom: 20px;
}

.pagination-container {
  display: flex;
  justify-content: flex-end;
  padding: 20px 0;
}

.condition-card {
  width: 100%;
  background-color: #F5F7FA;
}

.form-tip {
  font-size: 12px;
  color: #909399;
  margin-top: 4px;
}
</style>
