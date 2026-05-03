import { create } from 'zustand';
import type { DataSourceConfig, Dashboard } from '@/types';
import { datasourceApi, dashboardApi } from '@/services';

interface AppState {
  datasources: DataSourceConfig[];
  dashboards: Dashboard[];
  currentDashboard: Dashboard | null;
  selectedDatasource: string | null;
  loading: boolean;
  error: string | null;

  fetchDatasources: () => Promise<void>;
  fetchDashboards: () => Promise<void>;
  fetchDashboard: (id: string) => Promise<void>;
  addDatasource: (config: DataSourceConfig) => Promise<void>;
  updateDatasource: (id: string, config: DataSourceConfig) => Promise<void>;
  deleteDatasource: (id: string) => Promise<void>;
  testDatasource: (id: string) => Promise<boolean>;
  testDatasourceWithConfig: (config: DataSourceConfig) => Promise<boolean>;
  createDashboard: (dashboard: { title: string }) => Promise<string>;
  updateDashboard: (id: string, updates: Partial<Dashboard>) => Promise<void>;
  deleteDashboard: (id: string) => Promise<void>;
  setSelectedDatasource: (id: string | null) => void;
  clearError: () => void;
}

export const useAppStore = create<AppState>((set, get) => ({
  datasources: [],
  dashboards: [],
  currentDashboard: null,
  selectedDatasource: null,
  loading: false,
  error: null,

  fetchDatasources: async () => {
    set({ loading: true, error: null });
    try {
      const datasources = await datasourceApi.list();
      set({ datasources, loading: false });
    } catch (error: unknown) {
      set({ error: String(error), loading: false });
    }
  },

  fetchDashboards: async () => {
    set({ loading: true, error: null });
    try {
      const dashboards = await dashboardApi.list();
      set({ dashboards, loading: false });
    } catch (error: unknown) {
      set({ error: String(error), loading: false });
    }
  },

  fetchDashboard: async (id: string) => {
    set({ loading: true, error: null });
    try {
      const dashboard = await dashboardApi.get(id);
      set({ currentDashboard: dashboard, loading: false });
    } catch (error: unknown) {
      set({ error: String(error), loading: false });
    }
  },

  addDatasource: async (config: DataSourceConfig) => {
    set({ loading: true, error: null });
    try {
      const newConfig = await datasourceApi.create(config);
      set((state) => ({
        datasources: [...state.datasources, newConfig],
        loading: false,
      }));
    } catch (error: unknown) {
      set({ error: String(error), loading: false });
    }
  },

  updateDatasource: async (id: string, config: DataSourceConfig) => {
    set({ loading: true, error: null });
    try {
      const updatedConfig = await datasourceApi.update(id, config);
      set((state) => ({
        datasources: state.datasources.map((ds) =>
          ds.id === id ? updatedConfig : ds
        ),
        loading: false,
      }));
    } catch (error: unknown) {
      set({ error: String(error), loading: false });
    }
  },

  deleteDatasource: async (id: string) => {
    set({ loading: true, error: null });
    try {
      await datasourceApi.delete(id);
      set((state) => ({
        datasources: state.datasources.filter((ds) => ds.id !== id),
        selectedDatasource: state.selectedDatasource === id ? null : state.selectedDatasource,
        loading: false,
      }));
    } catch (error: unknown) {
      set({ error: String(error), loading: false });
    }
  },

  testDatasource: async (id: string): Promise<boolean> => {
    try {
      return await datasourceApi.testConnection(id);
    } catch {
      return false;
    }
  },

  testDatasourceWithConfig: async (config: DataSourceConfig): Promise<boolean> => {
    try {
      return await datasourceApi.testConnectionWithConfig(config);
    } catch {
      return false;
    }
  },

  createDashboard: async (dashboard: { title: string }): Promise<string> => {
    set({ loading: true, error: null });
    try {
      const newDashboard = await dashboardApi.create({ title: dashboard.title });
      set((state) => ({
        dashboards: [...state.dashboards, newDashboard],
        loading: false,
      }));
      return newDashboard.id || '';
    } catch (error: unknown) {
      set({ error: String(error), loading: false });
      return '';
    }
  },

  updateDashboard: async (id: string, updates: Partial<Dashboard>) => {
    set({ loading: true, error: null });
    try {
      const updated = await dashboardApi.update(id, updates);
      set((state) => ({
        dashboards: state.dashboards.map((d) =>
          d.id === id ? updated : d
        ),
        currentDashboard: state.currentDashboard?.id === id ? updated : state.currentDashboard,
        loading: false,
      }));
    } catch (error: unknown) {
      set({ error: String(error), loading: false });
    }
  },

  deleteDashboard: async (id: string) => {
    set({ loading: true, error: null });
    try {
      await dashboardApi.delete(id);
      set((state) => ({
        dashboards: state.dashboards.filter((d) => d.id !== id),
        currentDashboard: state.currentDashboard?.id === id ? null : state.currentDashboard,
        loading: false,
      }));
    } catch (error: unknown) {
      set({ error: String(error), loading: false });
    }
  },

  setSelectedDatasource: (id: string | null) => {
    set({ selectedDatasource: id });
  },

  clearError: () => {
    set({ error: null });
  },
}));
