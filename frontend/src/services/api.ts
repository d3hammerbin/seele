import axios from 'axios';
import type { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';
import { store } from '../store';
import { logoutUser, refreshToken } from '../store/slices/authSlice';
import { addNotification } from '../store/slices/uiSlice';

// API configuration
const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';
const API_TIMEOUT = 30000; // 30 seconds

// Create axios instance
const api: AxiosInstance = axios.create({
  baseURL: API_BASE_URL,
  timeout: API_TIMEOUT,
  headers: {
    'Content-Type': 'application/json',
  },
});

// Request interceptor to add auth token
api.interceptors.request.use(
  (config) => {
    const state = store.getState();
    const token = state.auth.token;
    
    if (token) {
      config.headers.Authorization = `Bearer ${token}`;
    }
    
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// Response interceptor to handle token refresh and errors
api.interceptors.response.use(
  (response: AxiosResponse) => {
    return response;
  },
  async (error) => {
    const originalRequest = error.config;
    
    // Handle 401 errors (unauthorized)
    if (error.response?.status === 401 && !originalRequest._retry) {
      originalRequest._retry = true;
      
      const state = store.getState();
      const refreshTokenValue = state.auth.refreshToken;
      
      if (refreshTokenValue) {
        try {
          // Attempt to refresh token
          await store.dispatch(refreshToken());
          
          // Retry original request with new token
          const newState = store.getState();
          const newToken = newState.auth.token;
          
          if (newToken) {
            originalRequest.headers.Authorization = `Bearer ${newToken}`;
            return api(originalRequest);
          }
        } catch (refreshError) {
          // Refresh failed, logout user
          store.dispatch(logoutUser());
          store.dispatch(addNotification({
            type: 'error',
            title: 'Session Expired',
            message: 'Your session has expired. Please log in again.',
            duration: 5000,
          }));
          return Promise.reject(refreshError);
        }
      } else {
        // No refresh token, logout user
        store.dispatch(logoutUser());
        store.dispatch(addNotification({
          type: 'error',
          title: 'Authentication Required',
          message: 'Please log in to continue.',
          duration: 5000,
        }));
      }
    }
    
    // Handle other HTTP errors
    if (error.response) {
      const { status, data } = error.response;
      
      // Handle specific error codes
      switch (status) {
        case 403:
          store.dispatch(addNotification({
            type: 'error',
            title: 'Access Denied',
            message: 'You do not have permission to perform this action.',
            duration: 5000,
          }));
          break;
        case 404:
          store.dispatch(addNotification({
            type: 'error',
            title: 'Not Found',
            message: 'The requested resource was not found.',
            duration: 5000,
          }));
          break;
        case 422:
          // Validation errors - let the component handle these
          break;
        case 429:
          store.dispatch(addNotification({
            type: 'warning',
            title: 'Rate Limited',
            message: 'Too many requests. Please try again later.',
            duration: 5000,
          }));
          break;
        case 500:
          store.dispatch(addNotification({
            type: 'error',
            title: 'Server Error',
            message: 'An internal server error occurred. Please try again later.',
            duration: 5000,
          }));
          break;
        default:
          if (status >= 500) {
            store.dispatch(addNotification({
              type: 'error',
              title: 'Server Error',
              message: data?.detail || 'An unexpected server error occurred.',
              duration: 5000,
            }));
          }
      }
    } else if (error.request) {
      // Network error
      store.dispatch(addNotification({
        type: 'error',
        title: 'Network Error',
        message: 'Unable to connect to the server. Please check your internet connection.',
        duration: 5000,
      }));
    }
    
    return Promise.reject(error);
  }
);

// API response types
export interface ApiResponse<T = any> {
  data: T;
  message?: string;
  success: boolean;
}

export interface PaginatedResponse<T = any> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

export interface ApiError {
  detail: string;
  code?: string;
  field?: string;
}

// Generic API methods
export class ApiService {
  protected baseUrl: string;
  
  constructor(baseUrl: string = '') {
    this.baseUrl = baseUrl;
  }
  
  protected getUrl(endpoint: string): string {
    return this.baseUrl ? `${this.baseUrl}${endpoint}` : endpoint;
  }
  
  async get<T = any>(endpoint: string, config?: AxiosRequestConfig): Promise<T> {
    const response = await api.get<T>(this.getUrl(endpoint), config);
    return response.data;
  }
  
  async post<T = any>(endpoint: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    const response = await api.post<T>(this.getUrl(endpoint), data, config);
    return response.data;
  }
  
  async put<T = any>(endpoint: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    const response = await api.put<T>(this.getUrl(endpoint), data, config);
    return response.data;
  }
  
  async patch<T = any>(endpoint: string, data?: any, config?: AxiosRequestConfig): Promise<T> {
    const response = await api.patch<T>(this.getUrl(endpoint), data, config);
    return response.data;
  }
  
  async delete<T = any>(endpoint: string, config?: AxiosRequestConfig): Promise<T> {
    const response = await api.delete<T>(this.getUrl(endpoint), config);
    return response.data;
  }
  
  // Helper method for paginated requests
  async getPaginated<T = any>(
    endpoint: string,
    params: {
      page?: number;
      pageSize?: number;
      [key: string]: any;
    } = {}
  ): Promise<PaginatedResponse<T>> {
    const response = await this.get<PaginatedResponse<T>>(endpoint, { params });
    return response;
  }
  
  // Helper method for file uploads
  async uploadFile<T = any>(
    endpoint: string,
    file: File,
    additionalData?: Record<string, any>,
    onUploadProgress?: (progressEvent: any) => void
  ): Promise<T> {
    const formData = new FormData();
    formData.append('file', file);
    
    if (additionalData) {
      Object.keys(additionalData).forEach(key => {
        formData.append(key, additionalData[key]);
      });
    }
    
    const response = await api.post<T>(this.getUrl(endpoint), formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
      onUploadProgress,
    });
    
    return response.data;
  }
  
  // Helper method for downloading files
  async downloadFile(
    endpoint: string,
    filename?: string,
    config?: AxiosRequestConfig
  ): Promise<void> {
    const response = await api.get(this.getUrl(endpoint), {
      ...config,
      responseType: 'blob',
    });
    
    const blob = new Blob([response.data]);
    const url = window.URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = filename || 'download';
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    window.URL.revokeObjectURL(url);
  }
}

// Export the configured axios instance
export default api;

// Export API base URL for use in other services
export { API_BASE_URL };