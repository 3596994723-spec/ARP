import { get, post, patch, del } from './index';
import type { ReportItem, ReportDetail, CitationDetail } from '@/types';

export interface ReportListParams {
  page?: number;
  page_size?: number;
  keyword?: string;
  status?: string;
}

export interface ReportListResponse {
  items: ReportItem[];
  total: number;
  page: number;
  page_size: number;
}

export const getReportList = (params?: ReportListParams) => {
  return get<ReportListResponse>('/report', { params });
};

export const getReportDetail = (reportId: number) => {
  return get<ReportDetail>(`/report/${reportId}`);
};

export const updateReportTitle = (reportId: number, reportTitle: string) => {
  return patch<{ report_id: number; report_title: string; message: string }>(
    `/report/${reportId}`,
    { report_title: reportTitle }
  );
};

export interface GenerateReportResult {
  task_id: number;
  report_id?: number | null;
  status: string;
  message: string;
}

export const generateReport = (taskId: number) => {
  return post<GenerateReportResult>(`/report/tasks/${taskId}/generate`);
};

// 溯源引用相关接口
export const getCitationDetail = (citationId: number) => {
  return get<CitationDetail>(`/citations/${citationId}`);
};

export interface CitationListParams {
  report_id?: number;
  task_id?: number;
  page?: number;
  page_size?: number;
}

export interface CitationListResponse {
  items: Array<{
    citation_id: number;
    citation_no: string;
    target_type: string;
    context_text: string;
    target_value: number | null;
    confidence_score: number | null;
  }>;
  total: number;
  page: number;
  page_size: number;
}

export const getCitationList = (params?: CitationListParams) => {
  return get<CitationListResponse>('/citations', { params });
};

// 删除财务报告
export const deleteReport = (reportId: number) => {
  return del<{ report_id: number; deleted: boolean; message: string }>(`/report/${reportId}`);
};

// 报告导出
export interface ExportReportRequest {
  format: 'docx' | 'pdf';
  include_citations?: boolean;
  include_conflicts?: boolean;
}

const getAuthToken = (): string | null => {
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

export const exportReport = async (reportId: number, params: ExportReportRequest): Promise<void> => {
  const token = getAuthToken();
  const response = await fetch(`/api/v1/report/${reportId}/export`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
    },
    body: JSON.stringify(params),
  });
  
  if (!response.ok) {
    throw new Error('导出失败');
  }
  
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  
  const contentDisposition = response.headers.get('content-disposition');
  let filename = `report.${params.format}`;
  if (contentDisposition) {
    // 优先匹配 RFC 5987 格式的 filename*=UTF-8''...
    const starMatches = contentDisposition.match(/filename\*=UTF-8''([^;]+)/i);
    if (starMatches && starMatches[1]) {
      try {
        filename = decodeURIComponent(starMatches[1].trim());
      } catch {
        filename = starMatches[1].trim();
      }
    } else {
      // 回退到普通 filename=... 格式
      const matches = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
      if (matches != null && matches[1]) {
        filename = matches[1].replace(/['"]/g, '');
        // 尝试解码 URL 编码的文件名
        if (/%[0-9A-Fa-f]{2}/.test(filename)) {
          try {
            filename = decodeURIComponent(filename);
          } catch {
            // 解码失败则保持原样
          }
        }
      }
    }
  }
  
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.URL.revokeObjectURL(url);
};

// 下载报告文件
export const downloadReportFile = (reportId: number, format: 'docx' | 'pdf') => {
  return `/api/v1/report/${reportId}/download?format=${format}`;
};

// 多期对比相关接口
export interface CompareReportItem {
  id: string;
  name: string;
  period: string;
  year: number;
  company: string;
  createTime: string;
  task_id?: number;
  report_period?: string;
}

export interface MetricComparison {
  code: string;
  name: string;
  category: string;
  unit: string;
  values: Record<string, number>;
  changes: Record<string, { value: number; percentage: number; trend: 'up' | 'down' | 'flat' }>;
}

export interface CompareResult {
  reports: CompareReportItem[];
  metrics: MetricComparison[];
  categories: string[];
  total_metrics: number;
}

export const getAvailableCompareReports = () => {
  return get<{ items: CompareReportItem[]; total: number }>('/report/compare/available-reports');
};

export const compareReports = (reportIds: number[]) => {
  return post<CompareResult>('/report/compare', { report_ids: reportIds });
};

// 导出多期对比报告
export const exportCompareReports = async (reportIds: number[], format: 'xlsx' | 'csv' = 'xlsx'): Promise<void> => {
  const token = getAuthToken();
  const response = await fetch(`/api/v1/report/compare/export`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
    },
    body: JSON.stringify({ report_ids: reportIds, format }),
  });
  
  if (!response.ok) {
    throw new Error('导出失败');
  }
  
  const blob = await response.blob();
  const url = window.URL.createObjectURL(blob);
  const link = document.createElement('a');
  link.href = url;
  
  const contentDisposition = response.headers.get('content-disposition');
  let filename = `对比报告.${format}`;
  if (contentDisposition) {
    const starMatches = contentDisposition.match(/filename\*=UTF-8''([^;]+)/i);
    if (starMatches && starMatches[1]) {
      try {
        filename = decodeURIComponent(starMatches[1].trim());
      } catch {
        filename = starMatches[1].trim();
      }
    } else {
      const matches = contentDisposition.match(/filename[^;=\n]*=((['"]).*?\2|[^;\n]*)/);
      if (matches != null && matches[1]) {
        filename = matches[1].replace(/['"]/g, '');
        if (/%[0-9A-Fa-f]{2}/.test(filename)) {
          try {
            filename = decodeURIComponent(filename);
          } catch {
            // ignore
          }
        }
      }
    }
  }
  
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  document.body.removeChild(link);
  window.URL.revokeObjectURL(url);
};
