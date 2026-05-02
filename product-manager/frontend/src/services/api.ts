import axios from "axios";
import type { AxiosInstance, AxiosRequestConfig, AxiosResponse } from "axios";
import type { ApiResponse, PaginatedResponse } from "@/types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_URL || "/api";

class ApiService {
  private client: AxiosInstance;

  constructor(baseURL: string) {
    this.client = axios.create({
      baseURL,
      timeout: 30000,
      headers: {
        "Content-Type": "application/json",
      },
    });

    this.client.interceptors.request.use(
      (config) => {
        const token = typeof window !== "undefined" ? localStorage.getItem("auth_token") : null;
        if (token) {
          config.headers.Authorization = `Bearer ${token}`;
        }
        return config;
      },
      (error) => {
        return Promise.reject(error);
      }
    );

    this.client.interceptors.response.use(
      (response) => response,
      (error) => {
        if (error.response?.status === 401) {
          if (typeof window !== "undefined") {
            localStorage.removeItem("auth_token");
            window.location.href = "/login";
          }
        }
        return Promise.reject(error);
      }
    );
  }

  async get<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    const response: AxiosResponse<T> = await this.client.get(url, config);
    return response.data;
  }

  async post<T>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    const response: AxiosResponse<T> = await this.client.post(url, data, config);
    return response.data;
  }

  async put<T>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    const response: AxiosResponse<T> = await this.client.put(url, data, config);
    return response.data;
  }

  async patch<T>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    const response: AxiosResponse<T> = await this.client.patch(url, data, config);
    return response.data;
  }

  async delete<T>(url: string, config?: AxiosRequestConfig): Promise<T> {
    const response: AxiosResponse<T> = await this.client.delete(url, config);
    return response.data;
  }
}

export const apiService = new ApiService(API_BASE_URL);

export const authApi = {
  login: async (email: string, password: string) => {
    const formData = new FormData();
    formData.append("username", email);
    formData.append("password", password);
    return apiService.post("/v1/auth/login", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
  },

  register: async (email: string, password: string, fullName: string) => {
    return apiService.post("/v1/auth/register", {
      email,
      password,
      full_name: fullName,
    });
  },

  refreshToken: async () => {
    return apiService.post("/v1/auth/refresh");
  },
};

export const projectApi = {
  getAll: async (organizationId?: string, skip = 0, limit = 50) => {
    const params = new URLSearchParams();
    if (organizationId) params.append("organization_id", organizationId);
    params.append("skip", skip.toString());
    params.append("limit", limit.toString());
    return apiService.get(`/v1/projects?${params}`);
  },

  getById: async (id: string) => {
    return apiService.get(`/v1/projects/${id}`);
  },

  create: async (data: any) => {
    return apiService.post("/v1/projects", data);
  },

  update: async (id: string, data: any) => {
    return apiService.patch(`/v1/projects/${id}`, data);
  },

  delete: async (id: string) => {
    return apiService.delete(`/v1/projects/${id}`);
  },
};

export const featureFlagApi = {
  getAll: async (projectId: string, isArchived = false, skip = 0, limit = 50) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    params.append("is_archived", isArchived.toString());
    params.append("skip", skip.toString());
    params.append("limit", limit.toString());
    return apiService.get(`/v1/feature-flags/flags?${params}`);
  },

  getById: async (id: string) => {
    return apiService.get(`/v1/feature-flags/flags/${id}`);
  },

  create: async (data: any) => {
    return apiService.post("/v1/feature-flags/flags", data);
  },

  update: async (id: string, data: any) => {
    return apiService.patch(`/v1/feature-flags/flags/${id}`, data);
  },

  delete: async (id: string) => {
    return apiService.delete(`/v1/feature-flags/flags/${id}`);
  },

  evaluate: async (flagKey: string, distinctId: string, properties?: Record<string, any>) => {
    return apiService.post("/v1/feature-flags/evaluate", {
      flag_key: flagKey,
      distinct_id: distinctId,
      properties,
    });
  },

  getSegments: async (projectId: string, isActive?: boolean) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (isActive !== undefined) params.append("is_active", isActive.toString());
    return apiService.get(`/v1/feature-flags/segments?${params}`);
  },
};

export const productAnalyticsApi = {
  captureEvent: async (data: any) => {
    return apiService.post("/v1/product-analytics/events", data);
  },

  captureEventsBatch: async (events: any[]) => {
    return apiService.post("/v1/product-analytics/events/batch", events);
  },

  getEvents: async (
    projectId: string,
    {
      eventName,
      userId,
      startTime,
      endTime,
      skip = 0,
      limit = 100,
    }: {
      eventName?: string;
      userId?: string;
      startTime?: string;
      endTime?: string;
      skip?: number;
      limit?: number;
    }
  ) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (eventName) params.append("event_name", eventName);
    if (userId) params.append("user_id", userId);
    if (startTime) params.append("start_time", startTime);
    if (endTime) params.append("end_time", endTime);
    params.append("skip", skip.toString());
    params.append("limit", limit.toString());
    return apiService.get(`/v1/product-analytics/events?${params}`);
  },

  getDAU: async (projectId: string, startDate?: string, endDate?: string) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (startDate) params.append("start_date", startDate);
    if (endDate) params.append("end_date", endDate);
    return apiService.get(`/v1/product-analytics/metrics/dau?${params}`);
  },

  analyzeFunnel: async (
    projectId: string,
    steps: string[],
    startDate?: string,
    endDate?: string
  ) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    params.append("steps", steps.join(","));
    if (startDate) params.append("start_date", startDate);
    if (endDate) params.append("end_date", endDate);
    return apiService.get(`/v1/product-analytics/metrics/funnel?${params}`);
  },

  analyzeRetention: async (
    projectId: string,
    {
      startEvent,
      returnEvent,
      startDate,
    }: {
      startEvent?: string;
      returnEvent?: string;
      startDate?: string;
    } = {}
  ) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (startEvent) params.append("start_event", startEvent);
    if (returnEvent) params.append("return_event", returnEvent);
    if (startDate) params.append("start_date", startDate);
    return apiService.get(`/v1/product-analytics/metrics/retention?${params}`);
  },
};

export const webAnalyticsApi = {
  capturePageView: async (data: any) => {
    return apiService.post("/v1/web-analytics/pageviews", data);
  },

  createSession: async (data: any) => {
    return apiService.post("/v1/web-analytics/sessions", data);
  },

  getDailyMetrics: async (projectId: string, startDate?: string, endDate?: string) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (startDate) params.append("start_date", startDate);
    if (endDate) params.append("end_date", endDate);
    return apiService.get(`/v1/web-analytics/metrics/daily?${params}`);
  },

  getTrafficSources: async (projectId: string, startDate?: string, endDate?: string) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (startDate) params.append("start_date", startDate);
    if (endDate) params.append("end_date", endDate);
    return apiService.get(`/v1/web-analytics/metrics/traffic-sources?${params}`);
  },

  getPagePerformance: async (projectId: string, startDate?: string, endDate?: string, limit = 20) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (startDate) params.append("start_date", startDate);
    if (endDate) params.append("end_date", endDate);
    params.append("limit", limit.toString());
    return apiService.get(`/v1/web-analytics/metrics/page-performance?${params}`);
  },
};

export const sessionReplayApi = {
  createRecording: async (data: any) => {
    return apiService.post("/v1/session-replay/recordings", data);
  },

  getRecordings: async (projectId: string, filters?: any) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (filters) {
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          params.append(key, value.toString());
        }
      });
    }
    return apiService.get(`/v1/session-replay/recordings?${params}`);
  },

  getById: async (id: string) => {
    return apiService.get(`/v1/session-replay/recordings/${id}`);
  },

  update: async (id: string, data: any) => {
    return apiService.patch(`/v1/session-replay/recordings/${id}`, data);
  },

  getEvents: async (recordingId: string, eventType?: string) => {
    const params = new URLSearchParams();
    if (eventType) params.append("event_type", eventType);
    return apiService.get(`/v1/session-replay/recordings/${recordingId}/events?${params}`);
  },

  addEvent: async (recordingId: string, data: any) => {
    return apiService.post(`/v1/session-replay/recordings/${recordingId}/events`, data);
  },

  getSnapshots: async (recordingId: string, snapshotType?: string) => {
    const params = new URLSearchParams();
    if (snapshotType) params.append("snapshot_type", snapshotType);
    return apiService.get(`/v1/session-replay/recordings/${recordingId}/snapshots?${params}`);
  },

  addSnapshot: async (recordingId: string, data: any) => {
    return apiService.post(`/v1/session-replay/recordings/${recordingId}/snapshots`, data);
  },

  getStats: async (projectId: string, startDate?: string, endDate?: string) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (startDate) params.append("start_date", startDate);
    if (endDate) params.append("end_date", endDate);
    return apiService.get(`/v1/session-replay/stats/summary?${params}`);
  },
};

export const surveyApi = {
  getAll: async (projectId: string, status?: string, surveyType?: string, skip = 0, limit = 50) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (status) params.append("status", status);
    if (surveyType) params.append("survey_type", surveyType);
    params.append("skip", skip.toString());
    params.append("limit", limit.toString());
    return apiService.get(`/v1/surveys?${params}`);
  },

  getById: async (id: string) => {
    return apiService.get(`/v1/surveys/${id}`);
  },

  create: async (data: any) => {
    return apiService.post("/v1/surveys", data);
  },

  update: async (id: string, data: any) => {
    return apiService.patch(`/v1/surveys/${id}`, data);
  },

  getQuestions: async (surveyId: string) => {
    return apiService.get(`/v1/surveys/${surveyId}/questions`);
  },

  addQuestion: async (surveyId: string, data: any) => {
    return apiService.post(`/v1/surveys/${surveyId}/questions`, data);
  },

  submitResponse: async (surveyId: string, data: any) => {
    return apiService.post(`/v1/surveys/${surveyId}/responses`, data);
  },

  getResponses: async (surveyId: string, filters?: any) => {
    const params = new URLSearchParams();
    if (filters) {
      Object.entries(filters).forEach(([key, value]) => {
        if (value !== undefined && value !== null) {
          params.append(key, value.toString());
        }
      });
    }
    return apiService.get(`/v1/surveys/${surveyId}/responses?${params}`);
  },

  getStats: async (surveyId: string) => {
    return apiService.get(`/v1/surveys/${surveyId}/stats`);
  },
};

export const pipelineApi = {
  getAll: async (projectId: string, pipelineType?: string, status?: string, isActive?: boolean, skip = 0, limit = 50) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (pipelineType) params.append("pipeline_type", pipelineType);
    if (status) params.append("status", status);
    if (isActive !== undefined) params.append("is_active", isActive.toString());
    params.append("skip", skip.toString());
    params.append("limit", limit.toString());
    return apiService.get(`/v1/data-pipeline/pipelines?${params}`);
  },

  getById: async (id: string) => {
    return apiService.get(`/v1/data-pipeline/pipelines/${id}`);
  },

  create: async (data: any) => {
    return apiService.post("/v1/data-pipeline/pipelines", data);
  },

  update: async (id: string, data: any) => {
    return apiService.patch(`/v1/data-pipeline/pipelines/${id}`, data);
  },

  run: async (id: string) => {
    return apiService.post(`/v1/data-pipeline/pipelines/${id}/run`);
  },

  getRuns: async (pipelineId: string, status?: string, startDate?: string, endDate?: string, skip = 0, limit = 50) => {
    const params = new URLSearchParams();
    if (status) params.append("status", status);
    if (startDate) params.append("start_date", startDate);
    if (endDate) params.append("end_date", endDate);
    params.append("skip", skip.toString());
    params.append("limit", limit.toString());
    return apiService.get(`/v1/data-pipeline/pipelines/${pipelineId}/runs?${params}`);
  },

  getSources: async (projectId: string, sourceType?: string, isActive?: boolean) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (sourceType) params.append("source_type", sourceType);
    if (isActive !== undefined) params.append("is_active", isActive.toString());
    return apiService.get(`/v1/data-pipeline/sources?${params}`);
  },

  createSource: async (data: any) => {
    return apiService.post("/v1/data-pipeline/sources", data);
  },

  getDestinations: async (projectId: string, destinationType?: string, isActive?: boolean) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (destinationType) params.append("destination_type", destinationType);
    if (isActive !== undefined) params.append("is_active", isActive.toString());
    return apiService.get(`/v1/data-pipeline/destinations?${params}`);
  },

  createDestination: async (data: any) => {
    return apiService.post("/v1/data-pipeline/destinations", data);
  },

  getTransformations: async (projectId: string, transformationType?: string, isActive?: boolean) => {
    const params = new URLSearchParams();
    params.append("project_id", projectId);
    if (transformationType) params.append("transformation_type", transformationType);
    if (isActive !== undefined) params.append("is_active", isActive.toString());
    return apiService.get(`/v1/data-pipeline/transformations?${params}`);
  },

  createTransformation: async (data: any) => {
    return apiService.post("/v1/data-pipeline/transformations", data);
  },
};
