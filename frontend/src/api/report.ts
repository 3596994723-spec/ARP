import { get, post } from './index';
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
