import { get, post, del } from './index';
import type { UploadedFile, TaskInfo } from '@/types';

export interface CreateTaskParams {
  task_name?: string;
  company_name?: string;
  report_period?: string;
  industry_type?: string;
}

export interface TaskListResponse {
  items: TaskInfo[];
  total: number;
  page: number;
  page_size: number;
}

export const createTask = (data: CreateTaskParams) => {
  return post<TaskInfo>('/upload/tasks', null, { params: data });
};

export const uploadFile = (taskId: number, file: File) => {
  const formData = new FormData();
  formData.append('file', file);
  return post<UploadedFile>(`/upload/tasks/${taskId}/files`, formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });
};

export const getFiles = (taskId: number) => {
  return get<{ files: UploadedFile[]; total: number } | UploadedFile[]>(`/upload/tasks/${taskId}/files`);
};

export const deleteFile = (fileId: number) => {
  return del<void>(`/upload/files/${fileId}`);
};

export const startProcess = (taskId: number) => {
  return post<void>(`/upload/tasks/${taskId}/process`);
};

export const getTaskList = (params?: { page?: number; page_size?: number }) => {
  return get<TaskListResponse>('/upload/tasks', { params });
};

export const getTaskDetail = (taskId: number) => {
  return get<TaskInfo>(`/upload/tasks/${taskId}`);
};
