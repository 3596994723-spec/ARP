// API 通用响应类型
export interface ApiResponse<T = any> {
  code: number;
  message: string;
  data: T;
  request_id: string;
  timestamp: string;
}

// 分页响应
export interface PaginatedResponse<T> {
  items: T[];
  pagination: {
    page: number;
    page_size: number;
    total: number;
    total_pages: number;
    has_prev: boolean;
    has_next: boolean;
  };
}

// 评价等级
export type EvaluationLevel = 'excellent' | 'good' | 'normal' | 'warning' | 'danger' | 'unknown';

// 任务状态
export type TaskStatus = 'pending' | 'uploading' | 'parsing' | 'analyzing' | 'generating' | 'completed' | 'error' | 'draft' | 'generated' | 'failed';

// 处理阶段
export type ProcessStage = 'parse' | 'metrics' | 'generate' | 'verify' | 'analyze' | 'report' | 'complete';
