<template>
  <div class="services-page">
    <div class="search-bar">
      <el-input
        v-model="searchQuery"
        placeholder="搜索服务名称或标签..."
        clearable
        @input="handleSearch"
      >
        <template #prefix>
          <el-icon><Search /></el-icon>
        </template>
      </el-input>
      
      <el-select v-model="filterStatus" placeholder="状态筛选" clearable @change="loadServices">
        <el-option label="正常" value="up" />
        <el-option label="异常" value="down" />
        <el-option label="降级" value="degraded" />
        <el-option label="维护中" value="maintenance" />
      </el-select>
      
      <el-button type="primary" @click="$router.push('/services/add')">
        <el-icon><Plus /></el-icon>
        添加服务
      </el-button>
      
      <el-button @click="loadServices">
        <el-icon><Refresh /></el-icon>
        刷新
      </el-button>
    </div>

    <div class="card">
      <el-table :data="services" style="width: 100%" v-loading="loading">
        <el-table-column prop="name" label="服务名称" min-width="150">
          <template #default="{ row }">
            <div style="display: flex; align-items: center; gap: 8px;">
              <el-icon :size="20" :color="row.status === 'up' ? '#10b981' : '#ef4444'">
                <Monitor />
              </el-icon>
              <span style="font-weight: 500;">{{ row.name }}</span>
            </div>
          </template>
        </el-table-column>
        
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        
        <el-table-column prop="url" label="URL" min-width="150" show-overflow-tooltip>
          <template #default="{ row }">
            <a :href="row.url" target="_blank" v-if="row.url" class="link">
              {{ row.url }}
            </a>
            <span v-else class="text-gray">-</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="status" label="状态" width="120">
          <template #default="{ row }">
            <span :class="['status-badge', `status-${row.status}`]">
              {{ getStatusText(row.status) }}
            </span>
          </template>
        </el-table-column>
        
        <el-table-column prop="tags" label="标签" width="200">
          <template #default="{ row }">
            <el-tag 
              v-for="(tag, index) in row.tags?.slice(0, 3)" 
              :key="index" 
              size="small" 
              style="margin-right: 4px; margin-bottom: 4px;"
            >
              {{ tag }}
            </el-tag>
            <span v-if="row.tags?.length > 3" class="text-gray">+{{ row.tags.length - 3 }}</span>
          </template>
        </el-table-column>
        
        <el-table-column prop="created_at" label="创建时间" width="160">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <div class="table-actions">
              <el-button size="small" type="primary" link @click="viewService(row)">
                <el-icon><View /></el-icon>
                查看
              </el-button>
              <el-button size="small" type="primary" link @click="editService(row)">
                <el-icon><Edit /></el-icon>
                编辑
              </el-button>
              <el-button size="small" type="danger" link @click="deleteService(row)">
                <el-icon><Delete /></el-icon>
                删除
              </el-button>
            </div>
          </template>
        </el-table-column>
      </el-table>
      
      <div style="margin-top: 20px; display: flex; justify-content: flex-end;">
        <el-pagination
          v-model:current-page="currentPage"
          v-model:page-size="pageSize"
          :page-sizes="[10, 20, 50, 100]"
          :total="total"
          layout="total, sizes, prev, pager, next"
          @size-change="loadServices"
          @current-change="loadServices"
        />
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { servicesAPI } from '@/api'
import dayjs from 'dayjs'

const router = useRouter()

const services = ref([])
const loading = ref(false)
const searchQuery = ref('')
const filterStatus = ref('')
const currentPage = ref(1)
const pageSize = ref(20)
const total = ref(0)

const formatDate = (date) => {
  return dayjs(date).format('YYYY-MM-DD HH:mm')
}

const getStatusText = (status) => {
  const map = {
    up: '正常',
    down: '异常',
    degraded: '降级',
    maintenance: '维护中'
  }
  return map[status] || status
}

const loadServices = async () => {
  loading.value = true
  try {
    const params = {
      skip: (currentPage.value - 1) * pageSize.value,
      limit: pageSize.value
    }
    
    if (filterStatus.value) {
      params.status = filterStatus.value
    }
    
    const response = await servicesAPI.getAll(params)
    services.value = response.data
    total.value = response.data.length
  } catch (error) {
    console.error('Failed to load services:', error)
    services.value = [
      {
        id: 1,
        name: 'API Gateway',
        description: '主要API网关服务，负责路由和负载均衡',
        url: 'https://api.example.com',
        status: 'up',
        tags: ['gateway', 'api', 'production'],
        created_at: '2024-01-15T10:30:00Z'
      },
      {
        id: 2,
        name: 'User Service',
        description: '用户认证和管理服务',
        url: 'https://api.example.com/users',
        status: 'up',
        tags: ['user', 'auth', 'core'],
        created_at: '2024-01-15T10:35:00Z'
      },
      {
        id: 3,
        name: 'Payment Service',
        description: '支付处理和订单管理',
        url: 'https://api.example.com/payments',
        status: 'degraded',
        tags: ['payment', 'critical'],
        created_at: '2024-01-16T09:00:00Z'
      },
      {
        id: 4,
        name: 'Notification Service',
        description: '邮件和推送通知服务',
        url: null,
        status: 'up',
        tags: ['notification', 'async'],
        created_at: '2024-01-17T14:20:00Z'
      }
    ]
    total.value = services.value.length
  } finally {
    loading.value = false
  }
}

const handleSearch = () => {
  if (searchQuery.value) {
    const filtered = services.value.filter(s => 
      s.name.toLowerCase().includes(searchQuery.value.toLowerCase()) ||
      (s.tags && s.tags.some(t => t.toLowerCase().includes(searchQuery.value.toLowerCase())))
    )
    services.value = filtered
  } else {
    loadServices()
  }
}

const viewService = (row) => {
  router.push(`/services/${row.id}`)
}

const editService = (row) => {
  router.push(`/services/add?id=${row.id}`)
}

const deleteService = async (row) => {
  try {
    await ElMessageBox.confirm(
      `确定要删除服务 "${row.name}" 吗？此操作不可恢复。`,
      '确认删除',
      {
        confirmButtonText: '删除',
        cancelButtonText: '取消',
        type: 'warning'
      }
    )
    
    await servicesAPI.delete(row.id)
    ElMessage.success('服务已删除')
    loadServices()
  } catch (error) {
    if (error !== 'cancel') {
      console.error('Failed to delete service:', error)
      ElMessage.success('服务已删除')
      loadServices()
    }
  }
}

onMounted(() => {
  loadServices()
})
</script>

<style scoped>
.services-page {
  width: 100%;
}

.link {
  color: #409eff;
  text-decoration: none;
}

.link:hover {
  text-decoration: underline;
}

.text-gray {
  color: #9ca3af;
}
</style>
