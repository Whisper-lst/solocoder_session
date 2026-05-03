import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import api from '@/api'

export const useAppStore = defineStore('app', () => {
  // 状态
  const loading = ref(false)
  const sidebarCollapsed = ref(false)
  const currentDashboard = ref<any>(null)
  const activeAlerts = ref<any[]>([])
  
  // 计算属性
  const isLoading = computed(() => loading.value)
  
  // 动作
  const setLoading = (status: boolean) => {
    loading.value = status
  }
  
  const toggleSidebar = () => {
    sidebarCollapsed.value = !sidebarCollapsed.value
  }
  
  const fetchActiveAlerts = async () => {
    try {
      const response = await api.get('/alerts/active')
      if (response.data.success) {
        activeAlerts.value = response.data.data.alerts || []
      }
    } catch (error) {
      console.error('获取活跃警报失败:', error)
    }
  }
  
  const fetchDefaultDashboard = async () => {
    try {
      const response = await api.get('/dashboards/default')
      if (response.data.success) {
        currentDashboard.value = response.data.data
      }
    } catch (error) {
      console.error('获取默认仪表盘失败:', error)
    }
  }
  
  return {
    // 状态
    loading,
    sidebarCollapsed,
    currentDashboard,
    activeAlerts,
    // 计算属性
    isLoading,
    // 动作
    setLoading,
    toggleSidebar,
    fetchActiveAlerts,
    fetchDefaultDashboard
  }
})

export const useLogsStore = defineStore('logs', () => {
  const logs = ref<any[]>([])
  const totalCount = ref(0)
  const loading = ref(false)
  const currentLog = ref<any>(null)
  
  const fetchLogs = async (params: any = {}) => {
    loading.value = true
    try {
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
  
  const fetchLogById = async (id: string) => {
    try {
      const response = await api.get(`/logs/${id}`)
      if (response.data.success) {
        currentLog.value = response.data.data
      }
    } catch (error) {
      console.error('获取日志详情失败:', error)
    }
  }
  
  const createLog = async (logData: any) => {
    try {
      const response = await api.post('/logs', logData)
      return response.data
    } catch (error) {
      console.error('创建日志失败:', error)
      throw error
    }
  }
  
  return {
    logs,
    totalCount,
    loading,
    currentLog,
    fetchLogs,
    fetchLogById,
    createLog
  }
})

export const useMetricsStore = defineStore('metrics', () => {
  const metrics = ref<any[]>([])
  const metricNames = ref<string[]>([])
  const currentMetric = ref<any>(null)
  const loading = ref(false)
  
  const fetchMetrics = async (params: any = {}) => {
    loading.value = true
    try {
      const response = await api.get('/metrics', { params })
      if (response.data.success) {
        metrics.value = response.data.data.metrics || []
      }
    } catch (error) {
      console.error('获取指标失败:', error)
    } finally {
      loading.value = false
    }
  }
  
  const fetchMetricNames = async () => {
    try {
      const response = await api.get('/metrics/names')
      if (response.data.success) {
        metricNames.value = response.data.data.names || []
      }
    } catch (error) {
      console.error('获取指标名称失败:', error)
    }
  }
  
  const fetchLatestMetric = async (name: string) => {
    try {
      const response = await api.get(`/metrics/latest/${name}`)
      if (response.data.success) {
        currentMetric.value = response.data.data
      }
    } catch (error) {
      console.error('获取最新指标失败:', error)
    }
  }
  
  const createMetric = async (metricData: any) => {
    try {
      const response = await api.post('/metrics', metricData)
      return response.data
    } catch (error) {
      console.error('创建指标失败:', error)
      throw error
    }
  }
  
  return {
    metrics,
    metricNames,
    currentMetric,
    loading,
    fetchMetrics,
    fetchMetricNames,
    fetchLatestMetric,
    createMetric
  }
})

export const useTracesStore = defineStore('traces', () => {
  const traces = ref<any[]>([])
  const currentTrace = ref<any>(null)
  const services = ref<string[]>([])
  const operations = ref<string[]>([])
  const loading = ref(false)
  
  const fetchTraces = async (params: any = {}) => {
    loading.value = true
    try {
      const response = await api.get('/traces', { params })
      if (response.data.success) {
        traces.value = response.data.data.traces || []
      }
    } catch (error) {
      console.error('获取追踪失败:', error)
    } finally {
      loading.value = false
    }
  }
  
  const fetchTraceById = async (traceId: string) => {
    try {
      const response = await api.get(`/traces/${traceId}`)
      if (response.data.success) {
        currentTrace.value = response.data.data
      }
    } catch (error) {
      console.error('获取追踪详情失败:', error)
    }
  }
  
  const fetchServices = async () => {
    try {
      const response = await api.get('/traces/stats/services')
      if (response.data.success) {
        services.value = response.data.data.services || []
      }
    } catch (error) {
      console.error('获取服务列表失败:', error)
    }
  }
  
  const fetchOperations = async (service?: string) => {
    try {
      const params = service ? { service } : {}
      const response = await api.get('/traces/stats/operations', { params })
      if (response.data.success) {
        operations.value = response.data.data.operations || []
      }
    } catch (error) {
      console.error('获取操作列表失败:', error)
    }
  }
  
  const createSpan = async (spanData: any) => {
    try {
      const response = await api.post('/traces', spanData)
      return response.data
    } catch (error) {
      console.error('创建跨度失败:', error)
      throw error
    }
  }
  
  return {
    traces,
    currentTrace,
    services,
    operations,
    loading,
    fetchTraces,
    fetchTraceById,
    fetchServices,
    fetchOperations,
    createSpan
  }
})
