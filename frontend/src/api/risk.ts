import { get } from './index';
import type { RiskReportItem, RiskReportDetail, RiskReportOverview } from '@/types';

export interface RiskReportListResponse {
  items: RiskReportItem[];
  total: number;
  page: number;
  page_size: number;
}

export const getRiskReports = (params?: { page?: number; page_size?: number }) => {
  return get<RiskReportListResponse>('/risk', { params });
};

export const getRiskReportDetail = (reportId: number) => {
  return get<RiskReportDetail>(`/risk/${reportId}`);
};

export const getRiskReportOverview = (reportId: number) => {
  return get<RiskReportOverview>(`/risk/${reportId}/overview`);
};
