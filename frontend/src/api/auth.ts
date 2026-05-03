import { apiClient } from './client';
import type { User, UserCreate, UserLogin, Token } from '@/models/types';


export const authAPI = {
  async register(data: UserCreate): Promise<User> {
    const response = await apiClient.post<User>('/auth/register', data);
    return response;
  },


  async login(data: UserLogin): Promise<Token> {
    const response = await apiClient.post<Token>('/auth/login/json', data);
    return response;
  },


  async loginWithForm(username: string, password: string): Promise<Token> {
    const formData = new FormData();
    formData.append('username', username);
    formData.append('password', password);
    
    const response = await apiClient.post<Token>('/auth/login', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
    return response;
  },


  async getCurrentUser(): Promise<User> {
    const response = await apiClient.get<User>('/auth/me');
    return response;
  },


  async logout(): Promise<{ message: string }> {
    const response = await apiClient.post<{ message: string }>('/auth/logout');
    return response;
  },


  setToken(token: string): void {
    apiClient.setToken(token);
  },


  getToken(): string | null {
    return apiClient.getToken();
  },


  clearToken(): void {
    apiClient.clearToken();
  },


  isAuthenticated(): boolean {
    return !!apiClient.getToken();
  },
};


export default authAPI;
