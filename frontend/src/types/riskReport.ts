import type { TaskStatus } from './api';

// 风险等级
export type RiskLevel = 'high' | 'medium' | 'warning' | 'normal';

// 风险分类编码
export type RiskCategoryCode = 'indicator' | 'articulation' | 'data_quality' | 'comprehensive';

// 企业基本信息
export interface EnterpriseBasicInfo {
  enterprise_name: string;
  enterprise_type: string;
  industry: string;
  registered_capital: string;
  report_period: string;
  currency_unit: string;
  report_date: string;
}

// 风险汇总项
export interface RiskSummaryItem {
  category_code: RiskCategoryCode;
  category_name: string;
  total_count: number;
  high_count: number;
  medium_count: number;
  warning_count: number;
  normal_count: number;
  overall_level: RiskLevel;
}

// 风险数据表格行
export interface RiskDataRow {
  label: string;
  value: string | number;
  reference?: string | number;
  unit?: string;
  level?: RiskLevel;
  deviation?: string;
}

// 具体风险检测项
export interface RiskItem {
  item_id: number;
  item_code: string;
  item_name: string;
  sub_category_name: string;
  risk_level: RiskLevel;
  description: string;
  analysis_text: string;
  data_rows: RiskDataRow[];
  risk_tips: string;
  suggestions?: string[];
}

// 风险子分类
export interface RiskSubCategory {
  sub_code: string;
  sub_name: string;
  risk_count: number;
  overall_level: RiskLevel;
  items: RiskItem[];
}

// 风险分类
export interface RiskCategory {
  category_code: RiskCategoryCode;
  category_no: string;
  category_name: string;
  description: string;
  overall_level: RiskLevel;
  total_count: number;
  sub_categories: RiskSubCategory[];
}

// 风险分析报告概览
export interface RiskReportOverview {
  report_id: number;
  enterprise_info: EnterpriseBasicInfo;
  report_title: string;
  generated_at: string;
  total_risk_count: number;
  high_risk_count: number;
  medium_risk_count: number;
  warning_risk_count: number;
  overall_level: RiskLevel;
  risk_summary: RiskSummaryItem[];
  overall_analysis: string;
  key_risks: string[];
}

// 风险分析报告详情
export interface RiskReportDetail {
  report_id: number;
  enterprise_info: EnterpriseBasicInfo;
  report_title: string;
  generated_at: string;
  overall_level: RiskLevel;
  total_risk_count: number;
  categories: RiskCategory[];
  overall_conclusion: string;
  improvement_suggestions: string[];
}

// 风险分析报告列表项
export interface RiskReportItem {
  report_id: number;
  task_id?: number;
  report_title: string;
  report_type: 'risk';
  report_type_name: string;
  enterprise_name: string;
  report_period: string;
  report_status: TaskStatus;
  total_risk_count: number;
  high_risk_count: number;
  overall_level: RiskLevel;
  category_count: number;
  summary: string;
  generated_at: string;
}
