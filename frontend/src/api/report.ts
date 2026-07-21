import { get, post } from './index';
import type { ReportItem, ReportDetail } from '@/types';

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
