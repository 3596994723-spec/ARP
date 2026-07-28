import axios, { AxiosInstance, AxiosRequestConfig, AxiosResponse } from 'axios';
import type { ApiResponse } from '@/types';
import { parseError, isAuthError, isRetryable, getErrorSuggestion } from '@/utils/errors';

// 扩展 AxiosError 类型以支持业务错误码
declare module 'axios' {
  interface AxiosError {
    bizCode?: number;
    friendlyMessage?: string;
    suggestion?: string;
    isRetryable?: boolean;
  }
}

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
  (response: AxiosResponse) => {
    const res: ApiResponse = response.data;
    // 业务成功：code === 0
    if (res.code === 0) {
      return res.data;
    }
    // 业务错误：使用统一错误处理
    const errorInfo = parseError(res);
    const error = new Error(errorInfo.message) as any;
    error.bizCode = errorInfo.code;
    error.friendlyMessage = errorInfo.message;
    error.suggestion = errorInfo.suggestion;
    error.isRetryable = errorInfo.category === 'retryable';
    error.data = res.data;
    error.requestId = res.request_id;

    // 认证错误：清除登录状态并跳转
    if (isAuthError(res.code)) {
      const isAuthRequest = response.config?.url?.includes('/auth/login') || response.config?.url?.includes('/auth/register');
      if (!isAuthRequest) {
        const token = getToken();
        if (token) {
          clearAuth();
          if (window.location.pathname !== '/login') {
            window.location.href = '/login';
          }
        }
      }
    }

    return Promise.reject(error);
  },
  (error) => {
    // HTTP 错误 / 网络错误
    const isAuthRequest = error.config?.url?.includes('/auth/login') || error.config?.url?.includes('/auth/register');

    // 401 未授权处理
    if (error.response?.status === 401 && !isAuthRequest) {
      const token = getToken();
      if (token) {
        clearAuth();
        if (window.location.pathname !== '/login') {
          window.location.href = '/login';
        }
      }
    }

    // 解析后端返回的业务错误（如果有）
    if (error.response?.data?.code) {
      const errorInfo = parseError(error.response.data);
      error.bizCode = errorInfo.code;
      // 优先使用后端返回的具体错误描述（如"密码长度不能少于8位"）
      const serverDetail = error.response.data?.data?.detail;
      error.friendlyMessage = serverDetail || errorInfo.message;
      error.suggestion = errorInfo.suggestion;
      error.isRetryable = errorInfo.category === 'retryable';
      error.requestId = error.response.data.request_id;
    } else {
      // 网络错误或其他错误
      const errorInfo = parseError(error);
      error.bizCode = errorInfo.code;
      error.friendlyMessage = errorInfo.message;
      error.suggestion = errorInfo.suggestion;
      error.isRetryable = errorInfo.category === 'retryable';
    }

    // 确保 message 是友好的
    if (error.friendlyMessage && error.friendlyMessage !== error.message) {
      error.message = error.friendlyMessage;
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

export const patch = <T = any>(url: string, data?: any, config?: AxiosRequestConfig): Promise<T> => {
  return request.patch(url, data, config);
};

export const del = <T = any>(url: string, config?: AxiosRequestConfig): Promise<T> => {
  return request.delete(url, config);
};

export default request;

// 导出错误处理工具，方便业务代码使用
export { parseError, isRetryable, getErrorSuggestion, isAuthError };
