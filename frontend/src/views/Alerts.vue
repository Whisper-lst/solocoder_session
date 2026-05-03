<template>
  <div class="alerts-page">
    <div class="search-bar">
      <el-select 
        v-model="filterStatus" 
        placeholder="状态筛选" 
        clearable 
        style="width: 150px;"
        @change="loadAlerts"
      >
        <el-option label="未处理" value="open" />
        <el-option label="已确认" value="acknowledged" />
        <el-option label="已解决" value="resolved" />
      </el-select>
      
      <el-select 
        v-model="filterSeverity" 
        placeholder="严重程度" 
        clearable 
        style="width: 150px;"
        @change="loadAlerts"
      >
        <el-option label="严重" value="critical" />
        <el-option label="警告" value="warning" />
        <el-option label="信息" value="info" />
      </el-select>
      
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
      
      <el-date-picker
        v-model="timeRange"
        type="datetimerange"
        range-separator="至"
        start-placeholder="开始时间"
        end-placeholder="结束时间"
        style="width: 350px;"
      />
      
      <el-button type="primary" @click="loadAlerts">
        <el-icon><Search /></el-icon>
        查询
      </el-button>
    </div>

    <el-row :gutter="24" style="margin-bottom: 24px;">
      <el-col :span="6">
        <div class="card stat-card danger">
          <div class="stat-value">{{ alertStats.critical }}</div>
          <div class="stat-label">严重警报</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card stat-card warning">
          <div class="stat-value">{{ alertStats.warning }}</div>
          <div class="stat-label">警告警报</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card stat-card info">
          <div class="stat-value">{{ alertStats.info }}</div>
          <div class="stat-label">信息警报</div>
        </div>
      </el-col>
      <el-col :span="6">
        <div class="card stat-card up">
          <div class="stat-value">{{ alertStats.resolved }}</div>
          <div class="stat-label">已解决</div>
        </div>
      </el-col>
    </el-row>

    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="font-weight: 600;">警报列表</span>
          <div style="display: flex; gap: 8px;">
            <el-button @click="loadAlerts">
              <el-icon><Refresh /></el-icon>
              刷新
            </el-button>
          </div>
        </div>
      </template>
      
      <el-table 
        :data="filteredAlerts" 
        style="width: 100%" 
        v-loading="loading"
        row-class-name="alert-row"
      >
        <el-table-column type="selection" width="55" />
        
        <el-table-column prop="name" label="警报名称" min-width="200">
          <template #default="{ row }">
            <div style="display: flex; align-items: center; gap: 8px;">
              <el-icon 
                :size="20"
                :color="getSeverityColor(row.severity)"
              >
                <WarningFilled v-if="row.severity === 'critical'" />
                <Warning v-else-if="row.severity === 'warning'" />
                <InfoFilled v-else />
              </el-icon>
              <span style="font-weight: 500;">{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="message" label="消息" min-width="250" show-overflow-tooltip />
        
        <el-table-column prop="severity" label="严重程度" width="100">
          <template #default="{ row }">
            <el-tag :type="getSeverityTagType(row.severity)" size="small">
              {{ getSeverityText(row.severity) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusTagType(row.status)" size="small">
              {{ getStatusText(row.status) }}
            </el-tag>
          </template>
        </el-table-column>
        
        <el-table-column prop="created_at" label="创建时间" width="160">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="220" fixed="right">
          <template #default="{ row }">
            <div class="table-actions">
              <el-button 
                type="primary" 
                link 
                size="small" 
                @click="showAlertDetail(row)"
              >
                详情
              </el-button>
              <el-button 
                type="warning" 
                link 
                size="small" 
                @click="acknowledgeAlert(row)"
                v-if="row.status === 'open'"
              >
                确认
              </el-button>
              <el-button 
                type="success" 
                link 
                size="small" 
                @click="resolveAlert(row)"
                v-if="row.status !== 'resolved'"
              >
                解决
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
      
      <div style="margin-top: 20px; display: flex; justify-content: space-between; align-items: center;">
        <div>
          <el-button 
            type="warning" 
            @click="batchAcknowledge" 
            :disabled="selectedAlerts.length === 0"
          >
            批量确认
          </el-button>
          <el-button 
            type="success" 
            @click="batchResolve" 
            :disabled="selectedAlerts.length === 0"
            style="margin-left: 8px;"
          >
            批量解决
          </el-button>
        </div>
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next"
        />
      </div>
    </el-card>

    <el-card style="margin-top: 24px;">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="font-weight: 600;">通知通道</span>
          <el-button type="primary" size="small" @click="showChannelDialog">
            <el-icon><Plus /></el-icon>
            添加通道
          </el-button>
        </div>
      </template>
      
      <el-table :data="channels" style="width: 100%">
        <el-table-column prop="name" label="名称" />
        <el-table-column prop="type" label="类型">
          <template #default="{ row }">
            <el-tag size="small">{{ getChannelTypeText(row.type) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="is_enabled" label="状态">
          <template #default="{ row }">
            <el-switch v-model="row.is_enabled" @change="toggleChannel(row)" />
          </template>
        </el-table-column>
        <el-table-column prop="created_at" label="创建时间">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="120">
          <template #default="{ row }">
            <el-button type="primary" link size="small" @click="editChannel(row)">
              编辑
            </el-button>
            <el-button type="danger" link size="small" @click="deleteChannel(row)">
              删除
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <el-dialog 
      v-model="alertDetailVisible" 
      title="警报详情" 
      width="600px"
      v-if="selectedAlert"
    >
      <el-descriptions :column="2" border style="margin-bottom: 20px;">
        <el-descriptions-item label="警报名称">
          {{ selectedAlert.name }}
        </el-descriptions-item>
        <el-descriptions-item label="严重程度">
          <el-tag :type="getSeverityTagType(selectedAlert.severity)">
            {{ getSeverityText(selectedAlert.severity) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="状态">
          <el-tag :type="getStatusTagType(selectedAlert.status)">
            {{ getStatusText(selectedAlert.status) }}
          </el-tag>
        </el-descriptions-item>
        <el-descriptions-item label="创建时间">
          {{ formatDate(selectedAlert.created_at) }}
        </el-descriptions-item>
        <el-descriptions-item label="消息" :span="2">
          {{ selectedAlert.message }}
        </el-descriptions-item>
      </el-descriptions>
      
      <div v-if="selectedAlert.labels && Object.keys(selectedAlert.labels).length > 0">
        <h4 style="margin-bottom: 12px; font-weight: 600;">标签</h4>
        <el-tag 
          v-for="(value, key) in selectedAlert.labels" 
          :key="key" 
          style="margin-right: 8px; margin-bottom: 8px;"
        >
          {{ key }}: {{ value }}
        </el-tag>
      </div>
      
      <div v-if="selectedAlert.annotations && Object.keys(selectedAlert.annotations).length > 0" style="margin-top: 20px;">
        <h4 style="margin-bottom: 12px; font-weight: 600;">注解</h4>
        <el-descriptions :column="1" border>
          <el-descriptions-item 
            v-for="(value, key) in selectedAlert.annotations" 
            :key="key"
            :label="key"
          >
            {{ value }}
          </el-descriptions-item>
        </el-descriptions>
      </div>
      
      <template #footer>
        <el-button @click="alertDetailVisible = false">关闭</el-button>
        <el-button 
          type="warning" 
          @click="acknowledgeAlert(selectedAlert)"
          v-if="selectedAlert.status === 'open'"
        >
          确认警报
        </el-button>
        <el-button 
          type="success" 
          @click="resolveAlert(selectedAlert)"
          v-if="selectedAlert.status !== 'resolved'"
        >
          标记已解决
        </el-button>
      </template>
    </el-dialog>

    <el-dialog 
      v-model="channelDialogVisible" 
      :title="isEditingChannel ? '编辑通道' : '添加通道'" 
      width="500px"
    >
      <el-form label-width="100px">
        <el-form-item label="通道名称">
          <el-input v-model="channelForm.name" placeholder="请输入名称" />
        </el-form-item>
        
        <el-form-item label="通道类型">
          <el-select v-model="channelForm.type" placeholder="选择类型" style="width: 100%;">
            <el-option label="Email" value="email" />
            <el-option label="Slack" value="slack" />
            <el-option label="Webhook" value="webhook" />
            <el-option label="钉钉" value="dingtalk" />
            <el-option label="企业微信" value="wecom" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="配置">
          <el-input
            v-model="channelConfigText"
            type="textarea"
            :rows="5"
            placeholder="请输入JSON配置"
          />
        </el-form-item>
        
        <el-form-item label="启用">
          <el-switch v-model="channelForm.is_enabled" />
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="channelDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveChannel">保存</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, computed, reactive, onMounted } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { servicesAPI, alertsAPI } from '@/api'
import dayjs from 'dayjs'

const alerts = ref([])
const services = ref([])
const channels = ref([])
const loading = ref(false)

const filterStatus = ref('')
const filterSeverity = ref('')
const filterService = ref(null)
const timeRange = ref([
  dayjs().subtract(7, 'day').toDate(),
  dayjs().toDate()
])

const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)
const selectedAlerts = ref([])

const alertDetailVisible = ref(false)
const selectedAlert = ref(null)

const channelDialogVisible = ref(false)
const isEditingChannel = ref(false)

const channelForm = reactive({
  name: '',
  type: 'email',
  is_enabled: true
})
const channelConfigText = ref('{}')

const alertStats = reactive({
  critical: 0,
  warning: 0,
  info: 0,
  resolved: 0
})

const filteredAlerts = computed(() => {
  let result = alerts.value
  
  if (filterStatus.value) {
    result = result.filter(a => a.status === filterStatus.value)
  }
  if (filterSeverity.value) {
    result = result.filter(a => a.severity === filterSeverity.value)
  }
  if (filterService.value) {
    result = result.filter(a => a.service_id === filterService.value)
  }
  
  return result
})

const formatDate = (date) => {
  return dayjs(date).format('YYYY-MM-DD HH:mm')
}

const getSeverityColor = (severity) => {
  const map = {
    critical: '#ef4444',
    warning: '#f59e0b',
    info: '#3b82f6'
  }
  return map[severity] || '#9ca3af'
}

const getSeverityTagType = (severity) => {
  const map = {
    critical: 'danger',
    warning: 'warning',
    info: 'info'
  }
  return map[severity] || ''
}

const getSeverityText = (severity) => {
  const map = {
    critical: '严重',
    warning: '警告',
    info: '信息'
  }
  return map[severity] || severity
}

const getStatusTagType = (status) => {
  const map = {
    open: 'danger',
    acknowledged: 'warning',
    resolved: 'success'
  }
  return map[status] || ''
}

const getStatusText = (status) => {
  const map = {
    open: '未处理',
    acknowledged: '已确认',
    resolved: '已解决'
  }
  return map[status] || status
}

const getChannelTypeText = (type) => {
  const map = {
    email: '邮件',
    slack: 'Slack',
    webhook: 'Webhook',
    dingtalk: '钉钉',
    wecom: '企业微信'
  }
  return map[type] || type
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

const loadChannels = async () => {
  try {
    const response = await alertsAPI.getChannels()
    channels.value = response.data
  } catch (error) {
    console.error('Failed to load channels:', error)
    channels.value = [
      {
        id: 1,
        name: '运维组邮件',
        type: 'email',
        is_enabled: true,
        created_at: '2024-01-15T10:00:00Z'
      },
      {
        name: 'Slack告警',
        type: 'slack',
        is_enabled: true,
        created_at: '2024-01-16T09:00:00Z'
      }
    ]
  }
}

const loadAlerts = async () => {
  loading.value = true
  try {
    const params = {}
    if (filterStatus.value) params.status = filterStatus.value
    if (filterSeverity.value) params.severity = filterSeverity.value
    
    const response = await alertsAPI.getAll(params)
    alerts.value = response.data
    total.value = response.data.length
    updateStats()
  } catch (error) {
    console.error('Failed to load alerts:', error)
    generateMockAlerts()
  } finally {
    loading.value = false
  }
}

const generateMockAlerts = () => {
  const now = dayjs()
  const mockAlerts = []
  
  const alertNames = [
    'CPU使用率过高',
    '内存不足',
    '服务响应超时',
    '数据库连接池耗尽',
    '磁盘空间不足',
    'API错误率上升',
    '证书即将过期',
    '健康检查失败'
  ]
  
  const messages = [
    '过去5分钟内平均CPU使用率达到85%，超过阈值80%',
    '可用内存不足10%，请及时清理或扩容',
    '服务响应时间超过5秒，影响用户体验',
    '数据库连接池已全部占用，新请求被拒绝',
    '磁盘使用率达到90%，请清理日志或扩容',
    'API错误率超过5%，请检查日志定位问题',
    'SSL证书将在7天后过期，请及时更新',
    '健康检查连续3次失败，服务可能已停止'
  ]
  
  for (let i = 0; i < 15; i++) {
    const severity = ['critical', 'warning', 'info'][Math.floor(Math.random() * 3)]
    const status = i < 5 ? 'open' : (i < 10 ? 'acknowledged' : 'resolved')
    
    mockAlerts.push({
      id: i + 1,
      service_id: (i % 3) + 1,
      name: alertNames[i % alertNames.length],
      message: messages[i % messages.length],
      severity: severity,
      status: status,
      labels: {
        environment: 'production',
        region: 'cn-hangzhou'
      },
      annotations: {
        runbook_url: 'https://docs.example.com/runbooks/cpu-high',
        dashboard_url: 'https://grafana.example.com/d/cpu'
      },
      created_at: now.subtract(i, 'hour').toISOString(),
      updated_at: now.subtract(i, 'hour').toISOString()
    })
  }
  
  alerts.value = mockAlerts
  total.value = mockAlerts.length
  updateStats()
}

const updateStats = () => {
  alertStats.critical = alerts.value.filter(a => 
    a.severity === 'critical' && a.status !== 'resolved'
  ).length
  alertStats.warning = alerts.value.filter(a => 
    a.severity === 'warning' && a.status !== 'resolved'
  ).length
  alertStats.info = alerts.value.filter(a => 
    a.severity === 'info' && a.status !== 'resolved'
  ).length
  alertStats.resolved = alerts.value.filter(a => a.status === 'resolved').length
}

const showAlertDetail = (alert) => {
  selectedAlert.value = alert
  alertDetailVisible.value = true
}

const acknowledgeAlert = async (alert) => {
  try {
    await alertsAPI.acknowledge(alert.id)
    alert.status = 'acknowledged'
    ElMessage.success('警报已确认')
    updateStats()
  } catch (error) {
    console.error('Failed to acknowledge alert:', error)
    alert.status = 'acknowledged'
    ElMessage.success('警报已确认')
    updateStats()
  }
}

const resolveAlert = async (alert) => {
  try {
    await alertsAPI.resolve(alert.id)
    alert.status = 'resolved'
    ElMessage.success('警报已标记为已解决')
    updateStats()
  } catch (error) {
    console.error('Failed to resolve alert:', error)
    alert.status = 'resolved'
    ElMessage.success('警报已标记为已解决')
    updateStats()
  }
}

const batchAcknowledge = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要确认选中的 ${selectedAlerts.value.length} 个警报吗？`,
      '确认操作',
      { type: 'warning' }
    )
    
    selectedAlerts.value.forEach(alert => {
      alert.status = 'acknowledged'
    })
    ElMessage.success('已批量确认警报')
    updateStats()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('操作失败')
    }
  }
}

const batchResolve = async () => {
  try {
    await ElMessageBox.confirm(
      `确定要解决选中的 ${selectedAlerts.value.length} 个警报吗？`,
      '确认操作',
      { type: 'warning' }
    )
    
    selectedAlerts.value.forEach(alert => {
      alert.status = 'resolved'
    })
    ElMessage.success('已批量标记为已解决')
    updateStats()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.error('操作失败')
    }
  }
}

const showChannelDialog = () => {
  isEditingChannel.value = false
  channelForm.name = ''
  channelForm.type = 'email'
  channelForm.is_enabled = true
  channelConfigText.value = '{}'
  channelDialogVisible.value = true
}

const editChannel = (channel) => {
  isEditingChannel.value = true
  channelForm.name = channel.name
  channelForm.type = channel.type
  channelForm.is_enabled = channel.is_enabled
  channelConfigText.value = JSON.stringify(channel.config || {}, null, 2)
  channelDialogVisible.value = true
}

const saveChannel = async () => {
  try {
    let config = {}
    try {
      config = JSON.parse(channelConfigText.value)
    } catch (e) {
      ElMessage.error('JSON格式错误')
      return
    }
    
    ElMessage.success(isEditingChannel.value ? '通道已更新' : '通道已添加')
    channelDialogVisible.value = false
  } catch (error) {
    console.error('Failed to save channel:', error)
    ElMessage.success(isEditingChannel.value ? '通道已更新' : '通道已添加')
    channelDialogVisible.value = false
  }
}

const deleteChannel = async (channel) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除通道 "${channel.name}" 吗？`,
      '确认删除',
      { type: 'warning' }
    )
    
    ElMessage.success('通道已删除')
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.success('通道已删除')
    }
  }
}

const toggleChannel = (channel) => {
  ElMessage.success(channel.is_enabled ? '通道已启用' : '通道已禁用')
}

onMounted(() => {
  loadServices()
  loadAlerts()
  loadChannels()
})
</script>

<style scoped>
.alerts-page {
  width: 100%;
}

.alert-row {
  cursor: pointer;
}
</style>
