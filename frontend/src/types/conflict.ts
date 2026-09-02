// 冲突严重程度
export type ConflictSeverity = 'high' | 'medium' | 'low';

// 冲突类型
export type ConflictType = 'arithmetic' | 'identity' | 'cross_statement' | 'consistency';

// 冲突状态
export type ConflictStatus = 'pending' | 'reviewing' | 'resolved' | 'ignored';

// 单条冲突记录
export interface ConflictItem {
  conflict_id: number;
  id?: number;
  task_id: number;
  conflict_type: ConflictType;
  conflict_type_name: string;
  metric_name: string;
  statement_source_a: string;
  value_a: number;
  value_a_display: string;
  check_type_name: string;
  value_b: number;
  value_b_display: string;
  difference: number;
  difference_display: string;
  difference_ratio: number;
  severity: ConflictSeverity;
  description: string;
  status: ConflictStatus;
  detected_at: string;
  calc_process?: string;
  related_metric_ids?: number[];
  related_statement_items?: string[];
  resolved_at?: string | null;
  resolved_note?: string | null;
}

// 冲突检测结果汇总
export interface ConflictResult {
  task_id: number;
  total_checked: number;
  total_conflicts: number;
  passed_checks: number;
  pass_rate: number;
  conflicts: ConflictItem[];
}
