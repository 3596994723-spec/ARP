export type ErrorSeverity = 'critical' | 'error' | 'warning' | 'info';

export interface ParseErrorDetail {
  category: string;
  severity: ErrorSeverity;
  title: string;
  description: string;
  suggestions: string[];
  affected_sheet?: string;
  affected_rows: number[];
  affected_columns: string[];
  extra?: Record<string, any>;
}

export interface ParseDiagnosticReport {
  success: boolean;
  summary: string;
  troubleshooting_guide?: string;
  error_count: number;
  warning_count: number;
  has_critical: boolean;
  errors: ParseErrorDetail[];
  warnings: ParseErrorDetail[];
  file_info: Record<string, any>;
}
