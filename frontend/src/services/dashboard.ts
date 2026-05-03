import apiClient from './api';
import type {
  Dashboard,
  DashboardCreate,
  DashboardUpdate,
} from '@/types';

export const dashboardApi = {
  list: async (): Promise<Dashboard[]> => {
    const response = await apiClient.get<Dashboard[]>('/dashboards/');
    return response.data;
  },

  get: async (id: string): Promise<Dashboard> => {
    const response = await apiClient.get<Dashboard>(`/dashboards/${id}`);
    return response.data;
  },

  create: async (dashboard: DashboardCreate): Promise<Dashboard> => {
    const response = await apiClient.post<Dashboard>('/dashboards/', dashboard);
    return response.data;
  },

  update: async (id: string, dashboard: DashboardUpdate): Promise<Dashboard> => {
    const response = await apiClient.put<Dashboard>(`/dashboards/${id}`, dashboard);
    return response.data;
  },

  delete: async (id: string): Promise<void> => {
    await apiClient.delete(`/dashboards/${id}`);
  },
};
