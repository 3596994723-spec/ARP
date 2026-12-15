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
  /** 解析失败原因（parse_status=failed 时由后端返回） */
  parse_error?: string | null;
  /** 解析到的工作表数量 */
  sheet_count?: number | null;
  parse_confidence?: number;
  detected_statement_type?: StatementType;
  uploaded_at: string;
}

// 待确认冲突涉及的来源报表
export interface PendingConfirmationSource {
  file_id: number;
  file_name: string;
  statement_type: string;
}

// 待确认冲突（同类型报表重复上传等）
export interface PendingConfirmation {
  conflict_type: string;
  description: string;
  source_statements: PendingConfirmationSource[];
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
  /** 是否存在解析失败的文件 */
  has_file_errors?: boolean;
  /** 待用户确认的数据冲突 */
  pending_confirmations?: PendingConfirmation[];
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
