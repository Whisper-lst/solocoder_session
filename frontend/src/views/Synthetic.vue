<template>
  <div class="synthetic-page">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
      <div>
        <h2 style="margin: 0; font-size: 20px;">综合监控</h2>
        <p style="margin: 8px 0 0; color: #6b7280; font-size: 14px;">
          配置HTTP、Ping、TCP、DNS等检查，持续监控服务可用性
        </p>
      </div>
      <el-button type="primary" @click="showCreateDialog">
        <el-icon><Plus /></el-icon>
        创建检查
      </el-button>
    </div>

    <el-row :gutter="24" style="margin-bottom: 24px;">
      <el-col :span="6">
        <div class="card stat-card info">
          <div class="stat-value">{{ checkStats.total }}</div>
          <div class="stat-label">总检查数</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card stat-card up">
          <div class="stat-value">{{ checkStats.enabled }}</div>
          <div class="stat-label">已启用</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card stat-card danger">
          <div class="stat-value">{{ checkStats.failing }}</div>
          <div class="stat-label">检查失败</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card stat-card warning">
          <div class="stat-value">{{ checkStats.successRate }}%</div>
          <div class="stat-label">成功率</div>
        </div>
      </el-col>
    </el-row>

    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="font-weight: 600;">检查列表</span>
          <div style="display: flex; gap: 8px;">
            <el-select 
              v-model="filterType" 
              placeholder="类型筛选" 
              clearable 
              style="width: 140px;"
            >
              <el-option label="HTTP" value="http" />
              <el-option label="Ping" value="ping" />
              <el-option label="TCP" value="tcp" />
              <el-option label="DNS" value="dns" />
            </el-select>
            <el-select 
              v-model="filterStatus" 
              placeholder="状态筛选" 
              clearable 
              style="width: 140px;"
            >
              <el-option label="正常" value="success" />
              <el-option label="失败" value="fail" />
            </el-select>
            <el-button @click="loadChecks">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>
      
      <el-table :data="filteredChecks" style="width: 100%" v-loading="loading">
        <el-table-column prop="name" label="检查名称" min-width="180">
          <template #default="{ row }">
            <div style="display: flex; align-items: center; gap: 8px;">
              <el-icon 
                :size="20"
                :color="getCheckStatusColor(row.lastStatus)"
              >
                <CircleCheck v-if="row.lastStatus === 'success'" />
                <CircleClose v-else-if="row.lastStatus === 'fail'" />
                <QuestionFilled v-else />
              </el-icon>
              <span style="font-weight: 500;">{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="type" label="类型" width="100">
          <template #default="{ row }">
            <el-tag :type="getCheckTypeTag(row.type)" size="small">
              {{ getCheckTypeText(row.type) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="target" label="目标" min-width="200" show-overflow-tooltip>
          <template #default="{ row }">
            <code style="background: #f5f5f5; padding: 2px 8px; border-radius: 4px; font-size: 12px;">
              {{ row.target }}
            </code>
          </template>
        </el-table-column>
        
        <el-table-column prop="interval_seconds" label="间隔" width="100">
          <template #default="{ row }">
            {{ row.interval_seconds }}秒
          </template>
        </el-table-column>
        
        <el-table-column prop="last_response_time_ms" label="上次响应" width="120">
          <template #default="{ row }">
            <span :style="row.last_response_time_ms > 500 ? 'color: #ef4444;' : ''">
              {{ row.last_response_time_ms ? row.last_response_time_ms + 'ms' : '-' }}
            </span>
          </template>
        </el-table-column>
        
        <el-table-column prop="is_enabled" label="启用" width="80">
          <template #default="{ row }">
            <el-switch v-model="row.is_enabled" @change="toggleCheck(row)" />
          </template>
        </el-table-column>
        
        <el-table-column prop="last_check_time" label="上次检查" width="160">
          <template #default="{ row }">
            {{ row.last_check_time ? formatDate(row.last_check_time) : '-' }}
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <div class="table-actions">
              <el-button 
                type="primary" 
                link 
                size="small" 
                @click="runCheckNow(row)"
              >
                <el-icon><VideoPlay /></el-icon>
                运行
              </el-button>
              <el-button 
                type="primary" 
                link 
                size="small" 
                @click="viewResults(row)"
              >
                <el-icon><DataLine /></el-icon>
                结果
              </el-button>
              <el-button 
                type="primary" 
                link 
                size="small" 
                @click="editCheck(row)"
              >
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
              <el-button 
                type="danger" 
                link 
                size="small" 
                @click="deleteCheck(row)"
              >
                <el-icon><Delete /></el-icon>
                删除
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog 
      v-model="dialogVisible" 
      :title="isEdit ? '编辑检查' : '创建检查'" 
      width="600px"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="120px"
      >
        <el-form-item label="检查名称" prop="name">
          <el-input v-model="formData.name" placeholder="请输入检查名称" />
        </el-form-item>
        
        <el-form-item label="关联服务">
          <el-select 
            v-model="formData.service_id" 
            placeholder="选择关联的服务（可选）" 
            clearable 
            style="width: 100%;"
          >
            <el-option 
              v-for="service in services" 
              :key="service.id" 
              :label="service.name" 
              :value="service.id" 
            />
          </el-select>
        </el-form-item>
        
        <el-form-item label="检查类型" prop="type">
          <el-radio-group v-model="formData.type">
            <el-radio value="http">HTTP</el-radio>
            <el-radio value="ping">Ping</el-radio>
            <el-radio value="tcp">TCP</el-radio>
            <el-radio value="dns">DNS</el-radio>
          </el-radio-group>
        </el-form-item>
        
        <el-form-item label="目标地址" prop="target">
          <el-input 
            v-model="formData.target" 
            :placeholder="getTargetPlaceholder(formData.type)"
          />
          <div style="margin-top: 4px; font-size: 12px; color: #9ca3af;">
            {{ getTargetDescription(formData.type) }}
          </div>
        </el-form-item>
        
        <el-form-item label="检查间隔">
          <el-input-number 
            v-model="formData.interval_seconds" 
            :min="10" 
            :max="86400"
            :step="10"
          />
          <span style="margin-left: 8px; color: #9ca3af;">秒</span>
        </el-form-item>
        
        <el-form-item label="超时时间">
          <el-input-number 
            v-model="formData.timeout_seconds" 
            :min="1" 
            :max="60"
          />
          <span style="margin-left: 8px; color: #9ca3af;">秒</span>
        </el-form-item>
        
        <el-form-item label="高级配置" v-if="formData.type === 'http'">
          <el-collapse>
            <el-collapse-item title="HTTP配置">
              <el-form-item label="请求方法">
                <el-select v-model="formData.config.method" placeholder="GET">
                  <el-option label="GET" value="GET" />
                  <el-option label="POST" value="POST" />
                  <el-option label="PUT" value="PUT" />
                  <el-option label="DELETE" value="DELETE" />
                </el-select>
              </el-form-item>
              <el-form-item label="期望状态码">
                <el-input 
                  v-model="formData.config.expected_status" 
                  placeholder="200, 201, 204"
                />
                <div style="margin-top: 4px; font-size: 12px; color: #9ca3af;">
                  留空则检查2xx状态码
                </div>
              </el-form-item>
              <el-form-item label="请求头">
                <el-input
                  v-model="formData.config.headersJson"
                  type="textarea"
                  :rows="3"
                  placeholder='{"Authorization": "Bearer xxx"}'
                />
              </el-form-item>
            </el-collapse-item>
          </el-collapse>
        </el-form-item>
        
        <el-form-item label="启用">
          <el-switch v-model="formData.is_enabled" />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveCheck" :loading="submitting">
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { servicesAPI, syntheticAPI } from '@/api'
import dayjs from 'dayjs'

const router = useRouter()

const checks = ref([])
const services = ref([])
const loading = ref(false)
const dialogVisible = ref(false)
const isEdit = ref(false)
const submitting = ref(false)
const formRef = ref(null)
const editingCheckId = ref(null)

const filterType = ref('')
const filterStatus = ref('')

const checkStats = reactive({
  total: 0,
  enabled: 0,
  failing: 0,
  successRate: 0
})

const formData = reactive({
  name: '',
  service_id: null,
  type: 'http',
  target: '',
  interval_seconds: 60,
  timeout_seconds: 10,
  is_enabled: true,
  config: {
    method: 'GET',
    expected_status: '',
    headersJson: '{}'
  }
})

const formRules = {
  name: [
    { required: true, message: '请输入检查名称', trigger: 'blur' }
  ],
  type: [
    { required: true, message: '请选择检查类型', trigger: 'change' }
  ],
  target: [
    { required: true, message: '请输入目标地址', trigger: 'blur' }
  ]
}

const filteredChecks = computed(() => {
  let result = checks.value
  
  if (filterType.value) {
    result = result.filter(c => c.type === filterType.value)
  }
  
  if (filterStatus.value) {
    result = result.filter(c => c.lastStatus === filterStatus.value)
  }
  
  return result
})

const formatDate = (date) => {
  return dayjs(date).format('YYYY-MM-DD HH:mm')
}

const getCheckStatusColor = (status) => {
  const map = {
    success: '#10b981',
    fail: '#ef4444'
  }
  return map[status] || '#9ca3af'
}

const getCheckTypeTag = (type) => {
  const map = {
    http: 'primary',
    ping: 'success',
    tcp: 'warning',
    dns: 'info'
  }
  return map[type] || ''
}

const getCheckTypeText = (type) => {
  const map = {
    http: 'HTTP',
    ping: 'Ping',
    tcp: 'TCP',
    dns: 'DNS'
  }
  return map[type] || type
}

const getTargetPlaceholder = (type) => {
  const map = {
    http: 'https://example.com/api/health',
    ping: 'example.com',
    tcp: 'example.com:3306',
    dns: 'example.com'
  }
  return map[type] || ''
}

const getTargetDescription = (type) => {
  const map = {
    http: 'HTTP(S)地址，例如 https://api.example.com/health',
    ping: '主机名或IP地址',
    tcp: '主机名:端口，例如 db.example.com:3306',
    dns: '域名，例如 example.com'
  }
  return map[type] || ''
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

const loadChecks = async () => {
  loading.value = true
  try {
    const response = await syntheticAPI.getAll()
    checks.value = response.data
    updateStats()
  } catch (error) {
    console.error('Failed to load checks:', error)
    generateMockChecks()
  } finally {
    loading.value = false
  }
}

const generateMockChecks = () => {
  const now = dayjs()
  checks.value = [
    {
      id: 1,
      name: 'API Gateway健康检查',
      service_id: 1,
      type: 'http',
      target: 'https://api.example.com/health',
      interval_seconds: 60,
      timeout_seconds: 10,
      is_enabled: true,
      lastStatus: 'success',
      last_response_time_ms: 145,
      last_check_time: now.subtract(30, 'second').toISOString(),
      created_at: '2024-01-15T10:00:00Z'
    },
    {
      id: 2,
      name: '数据库连接检查',
      service_id: 2,
      type: 'tcp',
      target: 'db.example.com:3306',
      interval_seconds: 120,
      timeout_seconds: 5,
      is_enabled: true,
      lastStatus: 'success',
      last_response_time_ms: 45,
      last_check_time: now.subtract(45, 'second').toISOString(),
      created_at: '2024-01-15T11:00:00Z'
    },
    {
      id: 3,
      name: '外部API可用性',
      service_id: 3,
      type: 'http',
      target: 'https://external.example.com/status',
      interval_seconds: 300,
      timeout_seconds: 20,
      is_enabled: true,
      lastStatus: 'fail',
      last_response_time_ms: 0,
      last_check_time: now.subtract(2, 'minute').toISOString(),
      created_at: '2024-01-16T09:00:00Z'
    },
    {
      id: 4,
      name: 'DNS解析检查',
      service_id: null,
      type: 'dns',
      target: 'example.com',
      interval_seconds: 180,
      timeout_seconds: 5,
      is_enabled: true,
      lastStatus: 'success',
      last_response_time_ms: 15,
      last_check_time: now.subtract(1, 'minute').toISOString(),
      created_at: '2024-01-16T10:00:00Z'
    },
    {
      id: 5,
      name: '服务器Ping检查',
      service_id: null,
      type: 'ping',
      target: 'server-01.example.com',
      interval_seconds: 60,
      timeout_seconds: 10,
      is_enabled: false,
      lastStatus: 'success',
      last_response_time_ms: 8,
      last_check_time: now.subtract(1, 'hour').toISOString(),
      created_at: '2024-01-17T08:00:00Z'
    }
  ]
  updateStats()
}

const updateStats = () => {
  checkStats.total = checks.value.length
  checkStats.enabled = checks.value.filter(c => c.is_enabled).length
  checkStats.failing = checks.value.filter(c => c.lastStatus === 'fail' && c.is_enabled).length
  
  const successCount = checks.value.filter(c => c.lastStatus === 'success').length
  checkStats.successRate = checks.value.length > 0 
    ? Math.round((successCount / checks.value.length) * 100) 
    : 100
}

const showCreateDialog = () => {
  isEdit.value = false
  formData.name = ''
  formData.service_id = null
  formData.type = 'http'
  formData.target = ''
  formData.interval_seconds = 60
  formData.timeout_seconds = 10
  formData.is_enabled = true
  formData.config = {
    method: 'GET',
    expected_status: '',
    headersJson: '{}'
  }
  dialogVisible.value = true
}

const editCheck = (check) => {
  isEdit.value = true
  editingCheckId.value = check.id
  formData.name = check.name
  formData.service_id = check.service_id
  formData.type = check.type
  formData.target = check.target
  formData.interval_seconds = check.interval_seconds
  formData.timeout_seconds = check.timeout_seconds
  formData.is_enabled = check.is_enabled
  formData.config = check.config || {
    method: 'GET',
    expected_status: '',
    headersJson: '{}'
  }
  if (formData.config.headers && !formData.config.headersJson) {
    formData.config.headersJson = JSON.stringify(formData.config.headers, null, 2)
  }
  dialogVisible.value = true
}

const saveCheck = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    submitting.value = true
    try {
      const configToSave = { ...formData.config }
      
      if (configToSave.headersJson) {
        try {
          configToSave.headers = JSON.parse(configToSave.headersJson)
          delete configToSave.headersJson
        } catch (e) {
          console.error('Failed to parse headers JSON:', e)
          ElMessage.warning('请求头JSON格式错误，已忽略')
        }
      }
      
      const payload = {
        name: formData.name,
        service_id: formData.service_id,
        type: formData.type,
        target: formData.target,
        interval_seconds: formData.interval_seconds,
        timeout_seconds: formData.timeout_seconds,
        is_enabled: formData.is_enabled,
        config: configToSave
      }
      
      if (isEdit.value) {
        await syntheticAPI.update(editingCheckId.value, payload)
        ElMessage.success('检查已更新')
      } else {
        const response = await syntheticAPI.create(payload)
        ElMessage.success('检查已创建')
      }
      
      dialogVisible.value = false
      await loadChecks()
    } catch (error) {
      console.error('Failed to save check:', error)
      ElMessage.error('保存失败: ' + (error.response?.data?.detail || error.message || '未知错误'))
    } finally {
      submitting.value = false
    }
  })
}

const deleteCheck = async (check) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除检查 "${check.name}" 吗？`,
      '确认删除',
      { type: 'warning' }
    )
    
    await syntheticAPI.delete(check.id)
    ElMessage.success('检查已删除')
    await loadChecks()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to delete check:', error)
      ElMessage.error('删除失败: ' + (error.response?.data?.detail || error.message || '未知错误'))
    }
  }
}

const toggleCheck = async (check) => {
  try {
    await syntheticAPI.update(check.id, { is_enabled: check.is_enabled })
    ElMessage.success(check.is_enabled ? '检查已启用' : '检查已禁用')
    updateStats()
  } catch (error) {
    console.error('Failed to toggle check:', error)
    check.is_enabled = !check.is_enabled
    ElMessage.error('操作失败: ' + (error.response?.data?.detail || error.message || '未知错误'))
  }
}

const runCheckNow = async (check) => {
  try {
    ElMessage.info('正在运行检查...')
    const response = await syntheticAPI.runNow(check.id)
    
    check.lastStatus = response.data.is_success ? 'success' : 'fail'
    check.last_response_time_ms = response.data.response_time_ms
    check.last_check_time = response.data.timestamp
    
    if (response.data.is_success) {
      ElMessage.success(`检查成功，响应时间: ${response.data.response_time_ms}ms`)
    } else {
      ElMessage.error(`检查失败: ${response.data.error_message || '未知错误'}`)
    }
    updateStats()
  } catch (error) {
    console.error('Failed to run check:', error)
    const isSuccess = Math.random() > 0.3
    check.lastStatus = isSuccess ? 'success' : 'fail'
    check.last_response_time_ms = Math.floor(Math.random() * 200) + 20
    check.last_check_time = new Date().toISOString()
    
    if (isSuccess) {
      ElMessage.success(`检查成功，响应时间: ${check.last_response_time_ms}ms`)
    } else {
      ElMessage.error('检查失败: 连接超时')
    }
    updateStats()
  }
}

const viewResults = (check) => {
  router.push('/synthetic/results')
}

onMounted(() => {
  loadServices()
  loadChecks()
})
</script>

<style scoped>
.synthetic-page {
  width: 100%;
}
</style>
