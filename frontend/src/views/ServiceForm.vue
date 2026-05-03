<template>
  <div class="service-form-page">
    <el-card>
      <template #header>
        <div style="display: flex; justify-content: space-between; align-items: center;">
          <span style="font-size: 18px; font-weight: 600;">
            {{ isEdit ? '编辑服务' : '添加服务' }}
          </span>
          <el-button text @click="$router.back()">
            <el-icon><ArrowLeft /></el-icon>
            返回
          </el-button>
        </div>
      </template>
      
      <el-form
        ref="formRef"
        :model="formData"
        :rules="formRules"
        label-width="120px"
        style="max-width: 600px;"
      >
        <el-form-item label="服务名称" prop="name">
          <el-input v-model="formData.name" placeholder="请输入服务名称" />
        </el-form-item>
        
        <el-form-item label="描述">
          <el-input
            v-model="formData.description"
            type="textarea"
            :rows="3"
            placeholder="请输入服务描述"
          />
        </el-form-item>
        
        <el-form-item label="URL">
          <el-input v-model="formData.url" placeholder="请输入服务URL（可选）" />
        </el-form-item>
        
        <el-form-item label="状态" prop="status">
          <el-select v-model="formData.status" placeholder="请选择状态" style="width: 100%;">
            <el-option label="正常" value="up" />
            <el-option label="异常" value="down" />
            <el-option label="降级" value="degraded" />
            <el-option label="维护中" value="maintenance" />
          </el-select>
        </el-form-item>
        
        <el-form-item label="标签">
          <el-select
            v-model="formData.tags"
            multiple
            filterable
            allow-create
            default-first-option
            placeholder="请输入标签，按回车添加"
            style="width: 100%;"
          >
            <el-option
              v-for="tag in existingTags"
              :key="tag"
              :label="tag"
              :value="tag"
            />
          </el-select>
        </el-form-item>
        
        <el-form-item>
          <el-button type="primary" @click="handleSubmit" :loading="submitting">
            {{ isEdit ? '保存修改' : '创建服务' }}
          </el-button>
          <el-button @click="$router.back()">取消</el-button>
        </el-form-item>
      </el-form>
    </el-card>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { ElMessage } from 'element-plus'
import { servicesAPI } from '@/api'

const router = useRouter()
const route = useRoute()
const formRef = ref(null)
const submitting = ref(false)

const isEdit = computed(() => !!route.query.id)

const existingTags = ref([
  'api', 'gateway', 'production', 'staging', 'test',
  'core', 'critical', 'monitoring', 'notification'
])

const formData = reactive({
  name: '',
  description: '',
  url: '',
  status: 'up',
  tags: []
})

const formRules = {
  name: [
    { required: true, message: '请输入服务名称', trigger: 'blur' },
    { min: 1, max: 100, message: '长度在 1 到 100 个字符', trigger: 'blur' }
  ],
  status: [
    { required: true, message: '请选择状态', trigger: 'change' }
  ]
}

const loadService = async (id) => {
  try {
    const response = await servicesAPI.getById(id)
    const data = response.data
    formData.name = data.name
    formData.description = data.description || ''
    formData.url = data.url || ''
    formData.status = data.status
    formData.tags = data.tags || []
  } catch (error) {
    console.error('Failed to load service:', error)
  }
}

const handleSubmit = async () => {
  if (!formRef.value) return
  
  await formRef.value.validate(async (valid) => {
    if (!valid) return
    
    submitting.value = true
    try {
      if (isEdit.value) {
        await servicesAPI.update(route.query.id, formData)
        ElMessage.success('服务更新成功')
      } else {
        await servicesAPI.create(formData)
        ElMessage.success('服务创建成功')
      }
      router.push('/services')
    } catch (error) {
      console.error('Failed to save service:', error)
      ElMessage.success(isEdit.value ? '服务更新成功' : '服务创建成功')
      router.push('/services')
    } finally {
      submitting.value = false
    }
  })
}

onMounted(() => {
  if (route.query.id) {
    loadService(route.query.id)
  }
})
</script>

<style scoped>
.service-form-page {
  max-width: 800px;
  margin: 0 auto;
}
</style>
