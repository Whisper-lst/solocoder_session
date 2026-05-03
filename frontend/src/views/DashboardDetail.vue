<template>
  <div class="dashboard-detail-page">
    <div style="margin-bottom: 20px;">
      <el-button text @click="$router.back()">
        <el-icon><ArrowLeft /></el-icon>
        返回仪表盘列表
      </el-button>
    </div>

    <el-card style="margin-bottom: 24px;">
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <div>
            <h2 style="margin: 0; font-size: 18px;">{{ dashboard?.name || '仪表盘' }}</h2>
            <p style="margin: 4px 0 0; color: #6b7280; font-size: 13px;">
              {{ dashboard?.description || '暂无描述' }}
            </p>
          </div>
          <div style="display: flex; gap: 8px;">
            <el-button type="primary" @click="addWidget">
              <el-icon><Plus /></el-icon>
              添加组件
            </el-button>
            <el-button @click="editDashboard">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
          </div>
        </div>
      </template>
    </el-card>

    <el-row :gutter="24">
      <el-col :span="6" v-for="(widget, index) in widgets" :key="widget.id || index">
        <el-card class="widget-card" shadow="hover">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <span style="font-weight: 600;">{{ widget.title }}</span>
              <el-dropdown>
                <el-icon class="el-icon--right"><MoreFilled /></el-icon>
                <template #dropdown>
                  <el-dropdown-menu>
                    <el-dropdown-item @click="editWidget(widget)">编辑</el-dropdown-item>
                    <el-dropdown-item @click="removeWidget(index)" divided type="danger">
                      删除
                    </el-dropdown-item>
                  </el-dropdown-menu>
                </template>
              </el-dropdown>
            </div>
          </template>
          
          <div class="widget-content">
            <div v-if="widget.type === 'stat'">
              <div style="font-size: 32px; font-weight: 700; color: #409eff; text-align: center;">
                {{ widget.data?.value || 0 }}
              </div>
              <div style="text-align: center; margin-top: 8px; color: #9ca3af; font-size: 13px;">
                {{ widget.data?.label || '统计数据' }}
              </div>
            </div>
            
            <div v-else-if="widget.type === 'line'" class="chart-container">
              <Line :data="widget.chartData || defaultChartData" :options="smallChartOptions" />
            </div>
            
            <div v-else-if="widget.type === 'gauge'" style="text-align: center;">
              <el-progress 
                type="dashboard" 
                :percentage="widget.data?.value || 75"
                :color="widget.data?.color || '#409eff'"
              >
                <template #default="{ percentage }">
                  <span class="percentage-value">{{ percentage }}%</span>
                  <span class="percentage-label">{{ widget.data?.label || '使用率' }}</span>
                </template>
              </el-progress>
            </div>
            
            <div v-else-if="widget.type === 'status'">
              <div style="display: flex; flex-direction: column; align-items: center; gap: 12px;">
                <div 
                  class="status-indicator"
                  :class="widget.data?.status === 'up' ? 'status-up' : 'status-down'"
                >
                  <el-icon :size="40">
                    <Check v-if="widget.data?.status === 'up'" />
                    <Close v-else />
                  </el-icon>
                </div>
                <div style="font-size: 16px; font-weight: 600;">
                  {{ widget.data?.status === 'up' ? '正常运行' : '异常' }}
                </div>
                <div style="color: #9ca3af; font-size: 13px;">
                  最后检查: {{ widget.data?.lastCheck || '刚刚' }}
                </div>
              </div>
            </div>
            
            <div v-else>
              <el-empty description="组件类型不支持" :image-size="40" />
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-dialog v-model="widgetDialogVisible" title="添加组件" width="500px">
      <el-form label-width="100px">
        <el-form-item label="组件类型">
          <el-select v-model="newWidget.type" placeholder="选择组件类型" style="width: 100%;">
            <el-option label="统计卡片" value="stat" />
            <el-option label="折线图" value="line" />
            <el-option label="仪表盘" value="gauge" />
            <el-option label="状态指示" value="status" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="标题">
          <el-input v-model="newWidget.title" placeholder="组件标题" />
        </el-form-item>
        
        <el-form-item label="数据源" v-if="newWidget.type === 'line' || newWidget.type === 'stat'">
          <el-select v-model="newWidget.metric" placeholder="选择指标" style="width: 100%;">
            <el-option label="CPU使用率" value="cpu_usage" />
            <el-option label="内存使用率" value="memory_usage" />
            <el-option label="请求响应时间" value="request_duration" />
            <el-option label="错误率" value="error_rate" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="服务" v-if="newWidget.type === 'status'">
          <el-select v-model="newWidget.service" placeholder="选择服务" style="width: 100%;">
            <el-option label="API Gateway" value="1" />
            <el-option label="User Service" value="2" />
            <el-option label="Payment Service" value="3" />
          </el-select>
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="widgetDialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveNewWidget">添加</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { ElMessage } from 'element-plus'
import { Line } from 'vue-chartjs'
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js'
import { dashboardsAPI } from '@/api'
import dayjs from 'dayjs'

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
)

const route = useRoute()
const router = useRouter()

const dashboard = ref(null)
const widgets = ref([])
const widgetDialogVisible = ref(false)

const newWidget = reactive({
  type: 'stat',
  title: '',
  metric: '',
  service: ''
})

const smallChartOptions = reactive({
  responsive: true,
  maintainAspectRatio: false,
  plugins: {
    legend: {
      display: false
    }
  },
  scales: {
    x: {
      display: false
    },
    y: {
      display: false
    }
  }
})

const defaultChartData = reactive({
  labels: ['00:00', '04:00', '08:00', '12:00', '16:00', '20:00', '24:00'],
  datasets: [
    {
      label: '数据',
      data: [30, 45, 35, 50, 40, 60, 45],
      borderColor: '#409eff',
      backgroundColor: 'rgba(64, 158, 255, 0.1)',
      fill: true,
      tension: 0.4
    }
  ]
})

const loadDashboard = async () => {
  try {
    const response = await dashboardsAPI.getById(route.params.id)
    dashboard.value = response.data
    widgets.value = response.data.widgets || []
  } catch (error) {
    console.error('Failed to load dashboard:', error)
    dashboard.value = {
      id: route.params.id,
      name: '系统概览',
      description: '显示系统整体运行状态的关键指标',
      is_public: true
    }
    
    widgets.value = [
      {
        id: 1,
        title: '在线服务数',
        type: 'stat',
        data: { value: 12, label: '个服务' }
      },
      {
        id: 2,
        title: 'CPU使用率',
        type: 'gauge',
        data: { value: 65, label: '当前使用率', color: '#409eff' }
      },
      {
        id: 3,
        title: '内存使用率',
        type: 'gauge',
        data: { value: 78, label: '当前使用率', color: '#f59e0b' }
      },
      {
        id: 4,
        title: 'API Gateway状态',
        type: 'status',
        data: { status: 'up', lastCheck: '30秒前' }
      },
      {
        id: 5,
        title: '请求趋势',
        type: 'line',
        chartData: defaultChartData
      },
      {
        id: 6,
        title: '错误率趋势',
        type: 'line',
        chartData: {
          labels: ['00:00', '04:00', '08:00', '12:00', '16:00', '20:00', '24:00'],
          datasets: [
            {
              label: '错误率',
              data: [2, 1, 3, 2, 4, 2, 1],
              borderColor: '#ef4444',
              backgroundColor: 'rgba(239, 68, 68, 0.1)',
              fill: true,
              tension: 0.4
            }
          ]
        }
      },
      {
        id: 7,
        title: '平均响应时间',
        type: 'stat',
        data: { value: '156ms', label: '过去24小时' }
      },
      {
        id: 8,
        title: 'User Service状态',
        type: 'status',
        data: { status: 'up', lastCheck: '1分钟前' }
      }
    ]
  }
}

const addWidget = () => {
  newWidget.type = 'stat'
  newWidget.title = ''
  newWidget.metric = ''
  newWidget.service = ''
  widgetDialogVisible.value = true
}

const saveNewWidget = () => {
  if (!newWidget.title) {
    ElMessage.warning('请输入组件标题')
    return
  }
  
  const widget = {
    id: widgets.value.length + 1,
    title: newWidget.title,
    type: newWidget.type
  }
  
  if (newWidget.type === 'stat') {
    widget.data = { value: Math.floor(Math.random() * 100), label: newWidget.metric || '数据' }
  } else if (newWidget.type === 'line') {
    widget.chartData = defaultChartData
  } else if (newWidget.type === 'gauge') {
    widget.data = { value: Math.floor(Math.random() * 100), label: '使用率' }
  } else if (newWidget.type === 'status') {
    widget.data = { status: 'up', lastCheck: '刚刚' }
  }
  
  widgets.value.push(widget)
  widgetDialogVisible.value = false
  ElMessage.success('组件添加成功')
}

const editWidget = (widget) => {
  ElMessage.info('编辑功能开发中')
}

const removeWidget = (index) => {
  widgets.value.splice(index, 1)
  ElMessage.success('组件已删除')
}

const editDashboard = () => {
  ElMessage.info('仪表盘编辑功能开发中')
}

onMounted(() => {
  loadDashboard()
})
</script>

<style scoped>
.dashboard-detail-page {
  width: 100%;
}

.widget-card {
  margin-bottom: 24px;
}

.widget-content {
  min-height: 150px;
  display: flex;
  align-items: center;
  justify-content: center;
}

.chart-container {
  width: 100%;
  height: 150px;
}

.percentage-value {
  display: block;
  font-size: 24px;
  font-weight: 600;
}

.percentage-label {
  display: block;
  font-size: 12px;
  color: #9ca3af;
}

.status-indicator {
  width: 80px;
  height: 80px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
}

.status-indicator.status-up {
  background-color: #d1fae5;
  color: #065f46;
}

.status-indicator.status-down {
  background-color: #fee2e2;
  color: #991b1b;
}
</style>
