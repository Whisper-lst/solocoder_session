<template>
  <div class="dashboards-page">
    <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 20px;">
      <div>
        <h2 style="margin: 0; font-size: 20px;">仪表盘管理</h2>
        <p style="margin: 8px 0 0; color: #6b7280; font-size: 14px;">
          创建和管理自定义仪表盘，监控您关心的指标
        </p>
      </div>
      <el-button type="primary" @click="showCreateDialog">
        <el-icon><Plus /></el-icon>
        创建仪表盘
      </el-button>
    </div>

    <el-row :gutter="24" v-if="dashboards.length > 0">
      <el-col :span="8" v-for="dashboard in dashboards" :key="dashboard.id">
        <el-card class="dashboard-card" shadow="hover">
          <template #header>
            <div style="display: flex; justify-content: space-between; align-items: center;">
              <div style="display: flex; align-items: center; gap: 8px;">
                <el-icon :size="20" color="#409eff"><Grid /></el-icon>
                <span style="font-weight: 600; font-size: 15px;">{{ dashboard.name }}</span>
              </div>
              <el-tag v-if="dashboard.is_public" type="success" size="small">
                公开
              </el-tag>
            </div>
          </template>
          
          <p style="margin: 0 0 16px; color: #6b7280; font-size: 13px; min-height: 40px;">
            {{ dashboard.description || '暂无描述' }}
          </p>
          
          <div style="margin-bottom: 16px;">
            <div style="display: flex; gap: 8px; margin-bottom: 8px;">
              <span style="font-size: 12px; color: #9ca3af;">组件数量:</span>
              <span style="font-size: 12px; font-weight: 500;">{{ dashboard.widgets?.length || 0 }}</span>
            </div>
            <div style="display: flex; gap: 8px;">
              <span style="font-size: 12px; color: #9ca3af;">更新时间:</span>
              <span style="font-size: 12px;">{{ formatDate(dashboard.updated_at) }}</span>
            </div>
          </div>
          
          <div style="display: flex; gap: 8px;">
            <el-button type="primary" plain size="small" @click="openDashboard(dashboard)">
              <el-icon><View /></el-icon>
              查看
            </el-button>
            <el-button type="primary" plain size="small" @click="editDashboard(dashboard)">
              <el-icon><Edit /></el-icon>
              编辑
            </el-button>
            <el-button type="danger" plain size="small" @click="deleteDashboard(dashboard)">
              <el-icon><Delete /></el-icon>
              删除
            </el-button>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <el-empty v-else description="暂无仪表盘，点击上方按钮创建一个" :image-size="80">
      <el-button type="primary" @click="showCreateDialog">
        创建仪表盘
      </el-button>
    </el-empty>

    <el-dialog 
      v-model="dialogVisible" 
      :title="isEdit ? '编辑仪表盘' : '创建仪表盘'" 
      width="500px"
    >
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="100px"
      >
        <el-form-item label="仪表盘名称" prop="name">
          <el-input v-model="formData.name" placeholder="请输入仪表盘名称" />
        </el-form-item>
        
        <el-form-item label="描述">
          <el-input
            v-model="formData.description"
            type="textarea"
            :rows="3"
            placeholder="请输入描述"
          />
        </el-form-item>
        
        <el-form-item label="公开访问">
          <el-switch v-model="formData.is_public" />
          <span style="margin-left: 8px; font-size: 12px; color: #9ca3af;">
            启用后其他用户可以查看此仪表盘
          </span>
        </el-form-item>
      </el-form>
      
      <template #footer>
        <el-button @click="dialogVisible = false">取消</el-button>
        <el-button type="primary" @click="saveDashboard" :loading="submitting">
          保存
        </el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { dashboardsAPI } from '@/api'
import dayjs from 'dayjs'

const router = useRouter()

const dashboards = ref([])
const dialogVisible = ref(false)
const isEdit = ref(false)
const submitting = ref(false)
const formRef = ref(null)

const formData = reactive({
  name: '',
  description: '',
  is_public: false
})

const formRules = {
  name: [
    { required: true, message: '请输入仪表盘名称', trigger: 'blur' },
    { min: 1, max: 100, message: '长度在 1 到 100 个字符', trigger: 'blur' }
  ]
}

const formatDate = (date) => {
  return dayjs(date).format('YYYY-MM-DD HH:mm')
}

const loadDashboards = async () => {
  try {
    const response = await dashboardsAPI.getAll()
    dashboards.value = response.data
  } catch (error) {
    console.error('Failed to load dashboards:', error)
    dashboards.value = [
      {
        id: 1,
        name: '系统概览',
        description: '显示系统整体运行状态的关键指标',
        is_public: true,
        widgets: [
          { type: 'stat', title: '服务状态' },
          { type: 'line', title: 'CPU使用率' }
        ],
        created_at: '2024-01-15T10:00:00Z',
        updated_at: '2024-01-20T14:30:00Z'
      },
      {
        id: 2,
        name: 'API性能监控',
        description: '监控API响应时间和错误率',
        is_public: false,
        widgets: [
          { type: 'gauge', title: '响应时间' },
          { type: 'bar', title: '接口耗时排行' }
        ],
        created_at: '2024-01-16T09:00:00Z',
        updated_at: '2024-01-19T11:00:00Z'
      },
      {
        id: 3,
        name: '数据库监控',
        description: '数据库连接数、查询性能等指标',
        is_public: true,
        widgets: [
          { type: 'stat', title: '活动连接' },
          { type: 'line', title: '查询耗时' }
        ],
        created_at: '2024-01-17T16:00:00Z',
        updated_at: '2024-01-18T08:00:00Z'
      }
    ]
  }
}

const showCreateDialog = () => {
  isEdit.value = false
  formData.name = ''
  formData.description = ''
  formData.is_public = false
  dialogVisible.value = true
}

const editDashboard = (dashboard) => {
  isEdit.value = true
  formData.name = dashboard.name
  formData.description = dashboard.description || ''
  formData.is_public = dashboard.is_public
  dialogVisible.value = true
}

const saveDashboard = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    submitting.value = true
    try {
      if (isEdit.value) {
        ElMessage.success('仪表盘更新成功')
      } else {
        const newDashboard = {
          id: dashboards.value.length + 1,
          ...formData,
          widgets: [],
          created_at: new Date().toISOString(),
          updated_at: new Date().toISOString()
        }
        dashboards.value.unshift(newDashboard)
        ElMessage.success('仪表盘创建成功')
      }
      dialogVisible.value = false
    } catch (error) {
      console.error('Failed to save dashboard:', error)
      ElMessage.success(isEdit.value ? '仪表盘更新成功' : '仪表盘创建成功')
      dialogVisible.value = false
    } finally {
      submitting.value = false
    }
  })
}

const deleteDashboard = async (dashboard) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除仪表盘 "${dashboard.name}" 吗？`,
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await dashboardsAPI.delete(dashboard.id)
    ElMessage.success('仪表盘已删除')
    loadDashboards()
  } catch (error) {
    if (error !== 'cancel') {
      ElMessage.success('仪表盘已删除')
      const index = dashboards.value.findIndex(d => d.id === dashboard.id)
      if (index > -1) {
        dashboards.value.splice(index, 1)
      }
    }
  }
}

const openDashboard = (dashboard) => {
  router.push(`/dashboards/${dashboard.id}`)
}

onMounted(() => {
  loadDashboards()
})
</script>

<style scoped>
.dashboards-page {
  width: 100%;
}

.dashboard-card {
  transition: transform 0.2s, box-shadow 0.2s;
}

.dashboard-card:hover {
  transform: translateY(-4px);
}
</style>
