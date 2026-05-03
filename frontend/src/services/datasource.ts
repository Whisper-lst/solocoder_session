import apiClient from './api';
import type {
  DataSourceConfig,
  DataSourceType,
  QueryRequest,
  QueryResult,
} from '@/types';

export const datasourceApi = {
  getSupportedTypes: async (): Promise<DataSourceType[]> => {
    const response = await apiClient.get<DataSourceType[]>('/datasources/types');
    return response.data;
  },

  list: async (): Promise<DataSourceConfig[]> => {
    const response = await apiClient.get<DataSourceConfig[]>('/datasources/');
    return response.data;
  },

  get: async (id: string): Promise<DataSourceConfig> => {
    const response = await apiClient.get<DataSourceConfig>(`/datasources/${id}`);
    return response.data;
  },

  create: async (config: DataSourceConfig): Promise<DataSourceConfig> => {
    const response = await apiClient.post<DataSourceConfig>('/datasources/', config);
    return response.data;
  },

  update: async (id: string, config: DataSourceConfig): Promise<DataSourceConfig> => {
    const response = await apiClient.put<DataSourceConfig>(`/datasources/${id}`, config);
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await apiClient.delete(`/datasources/${id}`);
  },

  testConnection: async (id: string): Promise<boolean> => {
    const response = await apiClient.post<{ connected: boolean }>(`/datasources/${id}/test`);
    return response.data.connected;
  },

  testConnectionWithConfig: async (config: DataSourceConfig): Promise<boolean> => {
    const response = await apiClient.post<{ connected: boolean }>('/datasources/test', config);
    return response.data.connected;
  },

  query: async (request: QueryRequest): Promise<QueryResult> => {
    const response = await apiClient.post<QueryResult>('/datasources/query', request);
    return response.data;
  },

  getMetricNames: async (datasourceId: string): Promise<string[]> => {
    const response = await apiClient.get<string[]>(`/datasources/${datasourceId}/metrics`);
    return response.data;
  },

  getLabelNames: async (datasourceId: string, metricName?: string): Promise<string[]> => {
    const params = metricName ? { metric_name: metricName } : {};
    const response = await apiClient.get<string[]>(`/datasources/${datasourceId}/labels`, { params });
    return response.data;
  },

  getLabelValues: async (
    datasourceId: string,
    labelName: string,
    metricName?: string
  ): Promise<string[]> => {
    const params = metricName ? { metric_name: metricName } : {};
    const response = await apiClient.get<string[]>(
      `/datasources/${datasourceId}/labels/${labelName}/values`,
      { params }
    );
    return response.data;
  },
};
