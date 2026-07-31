import { get, put } from './index';
import type { TaskStatus, ParseDiagnosticReport } from '@/types';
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

export const getParseDiagnostic = (taskId: number | string) => {
  return get<ParseDiagnosticReport>(`/parse/tasks/${taskId}/diagnostic`);
};

// 科目映射手动修正
export interface SubjectMappingFixRequest {
  statement_type: string;
  original_subject: string;
  correct_subject: string;
  amount?: number;
}

export const fixSubjectMapping = (taskId: number, data: SubjectMappingFixRequest) => {
  return put<{ success: boolean; message: string }>(
    `/parse/tasks/${taskId}/subject-mapping/fix`,
    data
  );
};

// 重新解析
export const reparseTask = (taskId: number) => {
  return put<{ task_id: number; status: string; message: string }>(
    `/parse/tasks/${taskId}/reparse`
  );
};
