import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse, InternalAxiosRequestConfig } from 'axios';
import type { Token } from '@/models/types';


class APIClient {
  private client: AxiosInstance;
  private token: string | null = null;
  private refreshTokenFn: (() => Promise<string>) | null = null;
  private isRefreshing = false;
  private refreshSubscribers: Array<(token: string) => void> = [];


  constructor(baseURL: string = '/api/v1') {
    this.client = axios.create({
      baseURL,
      timeout: 30000,
      headers: {
        'Content-Type': 'application/json',
      },
      withCredentials: true,
    });

    this.client.interceptors.request.use(
      this.handleRequest.bind(this),
      this.handleRequestError.bind(this)
    );

    this.client.interceptors.response.use(
      this.handleResponse.bind(this),
      this.handleResponseError.bind(this)
    );
  }


  private handleRequest(config: InternalAxiosRequestConfig): InternalAxiosRequestConfig {
    if (this.token) {
      config.headers.Authorization = `Bearer ${this.token}`;
    }
    return config;
  }


  private handleRequestError(error: any): Promise<never> {
    return Promise.reject(error);
  }


  private handleResponse(response: AxiosResponse): AxiosResponse {
    return response;
  }


  private async handleResponseError(error: any): Promise<any> {
    const originalRequest = error.config;

    if (error.response?.status === 401 && !originalRequest._retry) {
      if (this.isRefreshing) {
        return new Promise((resolve) => {
          this.refreshSubscribers.push((token: string) => {
            originalRequest.headers.Authorization = `Bearer ${token}`;
            resolve(this.client(originalRequest));
          });
        });
      }

      originalRequest._retry = true;
      this.isRefreshing = true;

      try {
        if (this.refreshTokenFn) {
          const newToken = await this.refreshTokenFn();
          this.setToken(newToken);
          this.onTokenRefreshed(newToken);
          return this.client(originalRequest);
        }
      } catch (refreshError) {
        this.clearToken();
        throw refreshError;
      } finally {
        this.isRefreshing = false;
      }
    }

    return Promise.reject(error);
  }


  private onTokenRefreshed(token: string): void {
    this.refreshSubscribers.forEach((callback) => callback(token));
    this.refreshSubscribers = [];
  }


  setToken(token: string): void {
    this.token = token;
    localStorage.setItem('auth_token', token);
  }


  getToken(): string | null {
    if (!this.token) {
      this.token = localStorage.getItem('auth_token');
    }
    return this.token;
  }


  clearToken(): void {
    this.token = null;
    localStorage.removeItem('auth_token');
  }


  setRefreshTokenFn(fn: () => Promise<string>): void {
    this.refreshTokenFn = fn;
  }


  async get<T = any>(url: string, config?: AxiosRequestConfig): Promise<T> {
    const response = await this.client.get<T>(url, config);
    return response.data;
  }


  async post<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    const response = await this.client.post<T>(url, data, config);
    return response.data;
  }


  async put<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    const response = await this.client.put<T>(url, data, config);
    return response.data;
  }


  async delete<T = any>(url: string, config?: AxiosRequestConfig): Promise<T> {
    const response = await this.client.delete<T>(url, config);
    return response.data;
  }


  async patch<T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    const response = await this.client.patch<T>(url, data, config);
    return response.data;
  }


  getInstance(): AxiosInstance {
    return this.client;
  }
}


export const apiClient = new APIClient();
export default apiClient;
