import type { EvaluationLevel } from './api';

// 指标大类
export type MetricCategory = 'profitability' | 'solvency' | 'operation' | 'growth' | 'cashflow' | 'structure' | 'debt';

// 维度得分
export interface CategoryScore {
  score: number;
  grade: EvaluationLevel;
  label: string;
}

// 指标分类信息
export interface MetricCategoryInfo {
  category_key: MetricCategory;
  category_name: string;
  count: number;
}

// 趋势数据点
export interface TrendDataPoint {
  period: string;
  value: number;
}

// 财务指标
export interface MetricItem {
  metric_id: number;
  metric_code: string;
  metric_name: string;
  metric_category: string;
  metric_category_key: MetricCategory;
  metric_value: number;
  metric_unit: string;
  display_value: string;
  trend: number | null;
  trend_direction: 'up' | 'down' | 'flat' | null;
  health_status: 'good' | 'normal' | 'warning' | 'poor' | null;
  health_score: number;
  previous_value?: number;
  yoy_change?: number;
  industry_avg?: number;
  evaluation_level?: EvaluationLevel;
  evaluation_text?: string;
  is_key_metric?: boolean;
}

// 指标结果集
export interface MetricsResult {
  task_id: number;
  total_metrics: number;
  healthy_count: number;
  warning_count: number;
  poor_count: number;
  composite_score: number;
  composite_grade: EvaluationLevel;
  metric_categories: MetricCategoryInfo[];
  category_scores: Record<MetricCategory, CategoryScore>;
  metrics: MetricItem[];
  message?: string;
  task_status?: string;
}

// 指标详情
export interface MetricDetail {
  metric_id: number;
  metric_code: string;
  metric_name: string;
  metric_category: string;
  metric_value: number;
  metric_unit: string;
  display_value: string;
  formula: string;
  description: string;
  trend_data: TrendDataPoint[];
  formula_desc?: string;
  calculation_process?: {
    formula: string;
    input_values: Record<string, any>;
    calculation_steps: any[];
  };
  trend_comparison?: {
    current: number;
    previous: number;
    yoy_change: number;
    industry_avg: number;
    evaluation: string;
  };
  source_citations?: {
    citation_id: number;
    citation_no: string;
    description: string;
  }[];
  health_status?: 'good' | 'normal' | 'warning' | 'poor' | null;
  health_score?: number;
  evaluation_text?: string;
  previous_value?: number;
  yoy_change?: number;
  is_key_metric?: boolean;
  calculation_status?: string;
  data_source_info?: Record<string, any>;
  source_statements?: any[];
  source_items_detail?: any[];
  calculation_method?: string;
  collected_at?: string;
  responsible_person?: string;
  data_quality_level?: string;
  verification_status?: string;
  verification_note?: string;
  verified_at?: string;
  verified_by?: string;
  data_trace_id?: string;
}
