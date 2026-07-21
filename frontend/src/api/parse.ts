import { get } from './index';
import type { TaskStatus } from '@/types';
import type { FinancialStatement, FinancialItem } from '@/types';

export interface ParseStatus {
  task_id: number;
  status: TaskStatus;
  total_files: number;
  parsed_files: number;
  failed_files: number;
  current_stage: string;
}

export const getParseStatus = (taskId: number) => {
  return get<ParseStatus>(`/parse/tasks/${taskId}/status`);
};

export const getStatements = (taskId: number) => {
  return get<FinancialStatement[]>(`/parse/tasks/${taskId}/statements`);
};

export const getFinancialItems = (taskId: number) => {
  return get<FinancialItem[]>(`/parse/tasks/${taskId}/items`);
};
