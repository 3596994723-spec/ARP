import { get, post } from './index';
import type { MetricsResult, MetricDetail } from '@/types';
import type { AuditResult } from '@/types';

export const getMetricsResult = (taskId: number) => {
  return get<MetricsResult>(`/analyze/tasks/${taskId}/metrics`);
};

export const getMetricDetail = (taskId: number, metricCode: string) => {
  return get<MetricDetail>(`/analyze/tasks/${taskId}/metrics/${metricCode}`);
};

export const getAuditResults = (taskId: number) => {
  return get<AuditResult>(`/analyze/tasks/${taskId}/audit`);
};

export const generateReport = (taskId: number) => {
  return post<void>(`/analyze/tasks/${taskId}/generate-report`);
};
