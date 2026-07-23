import { get } from './index';

export interface StatementItem {
  item_id: number;
  subject_code: string | null;
  subject_name_raw: string;
  subject_name_std: string | null;
  subject_category: string | null;
  original_value: number | null;
  normalized_value: number | null;
  display_value: string;
  period_value: string;
  row_number: number | null;
  col_number: number | null;
  cell_address: string | null;
  line_no: string | null;
  is_calculated: boolean;
  formula_expr: string | null;
  sheet_name: string | null;
  statement_name: string;
}

export interface StatementItemsResponse {
  statement_id: number;
  statement_name: string;
  sheet_name: string | null;
  items: StatementItem[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface StatementInfo {
  statement_id: number;
  statement_type: string;
  statement_type_name: string;
  statement_name: string;
  sheet_name: string | null;
  period_start: string | null;
  period_end: string | null;
  period_type: string | null;
  currency_unit: string;
  total_items: number;
  is_balanced: boolean | null;
}

export interface StatementListResponse {
  items: StatementInfo[];
  total: number;
}

export const getStatementList = (taskId?: number) => {
  return get<StatementListResponse>('/statements', { params: { task_id: taskId } });
};

export const getStatementDetail = (statementId: number) => {
  return get<StatementInfo>(`/statements/${statementId}`);
};

export const getStatementItems = (
  statementId: number,
  params?: {
    keyword?: string;
    category?: string;
    period_value?: string;
    page?: number;
    page_size?: number;
  }
) => {
  return get<StatementItemsResponse>(`/statements/${statementId}/items`, { params });
};
