import type { EvaluationLevel } from './api';

// 财务报表类型
export type StatementType = 'balance_sheet' | 'income_statement' | 'cash_flow_statement';

// 科目类别
export type SubjectCategory = 'asset' | 'liability' | 'equity' | 'revenue' | 'cost' | 'expense' | 'cashflow_in' | 'cashflow_out';

// 财务科目项
export interface FinancialItem {
  item_id: number;
  subject_name_raw: string;
  subject_name_std: string;
  subject_category: SubjectCategory;
  ending_value: number;
  beginning_value: number;
  row_number: number;
  cell_address_ending: string;
  cell_address_beginning: string;
  line_no: string;
  mapping_confidence: number;
  mapping_source: 'auto' | 'manual';
  source_info: {
    file_name: string;
    sheet_name: string;
    cell: string;
  };
}

// 财务报表
export interface FinancialStatement {
  statement_id: number;
  statement_type: StatementType;
  statement_name: string;
  period_end: string;
  period_begin?: string;
  currency_unit: string;
  is_balanced: boolean | null;
  items: FinancialItem[];
  summary: {
    total_assets_ending?: number;
    total_assets_beginning?: number;
    total_liabilities_ending?: number;
    total_equity_ending?: number;
    total_revenue?: number;
    total_profit?: number;
    net_profit?: number;
    operating_cashflow?: number;
    balance_check?: 'passed' | 'warning' | 'failed';
    balance_deviation?: number;
  };
}

// 结构化财务数据
export interface FinancialData {
  task_id: number;
  statements: FinancialStatement[];
}
