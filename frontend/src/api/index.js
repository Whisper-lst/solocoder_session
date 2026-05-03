import axios from 'axios'

const api = axios.create({
  baseURL: '/api',
  timeout: 10000,
  headers: {
    'Content-Type': 'application/json'
  }
})

api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error)
    return Promise.reject(error)
  }
)

export const servicesAPI = {
  getAll: (params = {}) => api.get('/services/', { params }),
  getById: (id) => api.get(`/services/${id}`),
  create: (data) => api.post('/services/', data),
  update: (id, data) => api.put(`/services/${id}`, data),
  delete: (id) => api.delete(`/services/${id}`),
  getHealth: (id) => api.get(`/services/${id}/health`),
  getStats: () => api.get('/services/stats/overview')
}

export const metricsAPI = {
  getAll: (params = {}) => api.get('/metrics/', { params }),
  getById: (id) => api.get(`/metrics/${id}`),
  create: (data) => api.post('/metrics/', data),
  createBatch: (data) => api.post('/metrics/batch', data),
  getNames: (serviceId) => api.get(`/metrics/service/${serviceId}/names`),
  getStats: (serviceId, metricName, params = {}) => 
    api.get(`/metrics/service/${serviceId}/stats`, { 
      params: { metric_name: metricName, ...params } 
    }),
  query: (data) => api.post('/metrics/query', data)
}

export const logsAPI = {
  getAll: (params = {}) => api.get('/logs/', { params }),
  getById: (id) => api.get(`/logs/${id}`),
  create: (data) => api.post('/logs/', data),
  createBatch: (data) => api.post('/logs/batch', data),
  getLevels: (serviceId) => api.get(`/logs/service/${serviceId}/levels`),
  getStats: (serviceId, params = {}) => 
    api.get(`/logs/service/${serviceId}/stats`, { params })
}

export const tracesAPI = {
  getAll: (params = {}) => api.get('/traces/', { params }),
  getById: (id) => api.get(`/traces/${id}`),
  create: (data) => api.post('/traces/', data),
  createBatch: (data) => api.post('/traces/batch', data),
  getByTraceId: (traceId) => api.get(`/traces/trace/${traceId}`),
  getStats: (serviceId, params = {}) => 
    api.get(`/traces/service/${serviceId}/stats`, { params })
}

export const dashboardsAPI = {
  getAll: (params = {}) => api.get('/dashboards/', { params }),
  getById: (id) => api.get(`/dashboards/${id}`),
  create: (data) => api.post('/dashboards/', data),
  update: (id, data) => api.put(`/dashboards/${id}`, data),
  delete: (id) => api.delete(`/dashboards/${id}`),
  duplicate: (id, newName) => 
    api.post(`/dashboards/${id}/duplicate`, null, { params: { new_name: newName } })
}

export const alertsAPI = {
  getAll: (params = {}) => api.get('/alerts/', { params }),
  getById: (id) => api.get(`/alerts/${id}`),
  create: (data) => api.post('/alerts/', data),
  update: (id, data) => api.put(`/alerts/${id}`, data),
  acknowledge: (id) => api.post(`/alerts/${id}/acknowledge`),
  resolve: (id) => api.post(`/alerts/${id}/resolve`),
  getOverview: () => api.get('/alerts/stats/overview'),
  getChannels: (params = {}) => api.get('/alerts/channels/', { params }),
  createChannel: (data) => api.post('/alerts/channels/', data),
  updateChannel: (id, data) => api.put(`/alerts/channels/${id}`, data),
  deleteChannel: (id) => api.delete(`/alerts/channels/${id}`)
}

export const syntheticAPI = {
  getAll: (params = {}) => api.get('/synthetic/', { params }),
  getById: (id) => api.get(`/synthetic/${id}`),
  create: (data) => api.post('/synthetic/', data),
  update: (id, data) => api.put(`/synthetic/${id}`, data),
  delete: (id) => api.delete(`/synthetic/${id}`),
  runNow: (id) => api.post(`/synthetic/${id}/run`),
  getResults: (id, params = {}) => api.get(`/synthetic/${id}/results`, { params }),
  getStats: (id, params = {}) => api.get(`/synthetic/${id}/stats`, { params })
}

export default api
