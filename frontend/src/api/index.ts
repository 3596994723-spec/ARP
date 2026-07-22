import axios, { AxiosInstance, AxiosRequestConfig } from 'axios';
import type { ApiResponse } from '@/types';

const request: AxiosInstance = axios.create({
  baseURL: '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

const getTokenFromStorage = (): string | null => {
  try {
    const authStorage = localStorage.getItem('sbt-auth-storage');
    if (authStorage) {
      const parsed = JSON.parse(authStorage);
      return parsed.state?.token || null;
    }
  } catch {
    // ignore
  }
  return null;
};

export const setAuthToken = (token: string | null) => {
  if (token) {
    request.defaults.headers.common['Authorization'] = `Bearer ${token}`;
  } else {
    delete request.defaults.headers.common['Authorization'];
  }
};

const initializedToken = getTokenFromStorage();
if (initializedToken) {
  setAuthToken(initializedToken);
}

const getToken = (): string | null => {
  const headerToken = request.defaults.headers.common['Authorization'] as string | undefined;
  if (headerToken && headerToken.startsWith('Bearer ')) {
    return headerToken.substring(7);
  }
  return getTokenFromStorage();
};

const clearAuth = () => {
  setAuthToken(null);
  try {
    localStorage.removeItem('sbt-auth-storage');
  } catch {
    // ignore
  }
};

request.interceptors.request.use(
  (config) => {
    const requestId = `req_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    config.headers['X-Request-ID'] = requestId;
    const token = getToken();
    if (token) {
      config.headers['Authorization'] = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

request.interceptors.response.use(
  (response) => {
    const res: ApiResponse = response.data;
    if (res.code !== 0) {
      return Promise.reject(new Error(res.message || '请求失败'));
    }
    return res.data;
  },
  (error) => {
    const isAuthRequest = error.config?.url?.includes('/auth/login') || error.config?.url?.includes('/auth/register');
    if (error.response?.status === 401 && !isAuthRequest) {
      const token = getToken();
      if (token) {
        clearAuth();
        if (window.location.pathname !== '/login') {
          window.location.href = '/login';
        }
      }
    }
    return Promise.reject(error);
  }
);

export const get = <T = any>(url: string, config?: AxiosRequestConfig): Promise<T> => {
  return request.get(url, config);
};

export const post = <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> => {
  return request.post(url, data, config);
};

export const put = <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> => {
  return request.put(url, data, config);
};

export const del = <T = any>(url: string, config?: AxiosRequestConfig): Promise<T> => {
  return request.delete(url, config);
};

export default request;
