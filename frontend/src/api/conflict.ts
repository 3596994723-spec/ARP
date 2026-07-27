import { get, post } from './index';
import type { ConflictResult } from '@/types';

export interface GetConflictsParams {
  severity?: string;
  conflict_type?: string;
  status?: string;
  page?: number;
  page_size?: number;
}

export const getConflicts = (taskId: number, params?: GetConflictsParams) => {
  return get<ConflictResult>(`/conflict/tasks/${taskId}`, { params });
};

export const resolveConflict = (taskId: number, conflictId: number, note?: string) => {
  return post(`/conflict/tasks/${taskId}/conflicts/${conflictId}/resolve`, null, {
    params: { resolution_note: note },
  });
};
