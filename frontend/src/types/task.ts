import type { TaskStatus, ProcessStage } from './api';
import type { StatementType } from './financial';

// 上传文件
export interface UploadedFile {
  file_id: number;
  task_id: number;
  original_filename: string;
  stored_filename: string;
  file_size: number;
  file_type: string;
  statement_type_hint: StatementType | null;
  parse_status: 'pending' | 'parsing' | 'parsed' | 'failed';
  parse_confidence?: number;
  detected_statement_type?: StatementType;
  uploaded_at: string;
}

// 任务信息
export interface TaskInfo {
  task_id: number;
  task_no: string;
  task_name: string;
  task_status: TaskStatus;
  company_name: string | null;
  report_period: string | null;
  industry_type: string;
  created_at: string;
}

// 进度事件
export interface ProgressEvent {
  stage: ProcessStage;
  stage_name: string;
  progress_percent: number;
  message: string;
  timestamp: string;
}

// 完成事件
export interface CompleteEvent {
  stage: 'complete';
  progress_percent: number;
  message: string;
  report_id: number;
  download_url: string;
  preview_url: string;
}

// 阶段切换事件
export interface StageChangeEvent {
  previous_stage: ProcessStage;
  new_stage: ProcessStage;
  new_stage_name: string;
  message?: string;
}
