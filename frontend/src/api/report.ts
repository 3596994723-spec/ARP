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

export const generateReport = (taskId: number) => {
  return post<{ task_id: number; report_id: number; status: string; message: string }>(
    `/report/tasks/${taskId}/generate`
  );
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
