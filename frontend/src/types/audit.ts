// 勾稽校验状态
export type AuditStatus = 'passed' | 'warning' | 'failed' | 'skipped';

// 严重程度
export type SeverityLevel = 'severe' | 'medium' | 'mild' | 'info';

// 单条勾稽规则结果
export interface AuditRuleResult {
  audit_id: number;
  rule_code: string;
  rule_name: string;
  rule_category: string;
  check_status: AuditStatus;
  severity_level: SeverityLevel;
  expected_value: number | null;
  actual_value: number | null;
  deviation_amount: number;
  deviation_rate: number;
  check_formula: string;
  analysis_conclusion: string;
  suggestion: string | null;
  related_items: number[];
}

// 勾稽校验汇总
export interface AuditSummary {
  total_rules: number;
  passed: number;
  warning: number;
  failed: number;
  skipped: number;
  blocking_issues: number;
}

// 勾稽校验结果
export interface AuditResult {
  task_id: number;
  summary: AuditSummary;
  results: AuditRuleResult[];
}
