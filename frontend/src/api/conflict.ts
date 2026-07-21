import { get } from './index';
import type { ConflictResult } from '@/types';

export const getConflicts = (taskId: number) => {
  return get<ConflictResult>(`/conflict/tasks/${taskId}`);
};
