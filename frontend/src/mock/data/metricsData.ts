import type { MetricsResult, MetricItem, MetricDetail } from '@/types';

// 指标列表
export const mockMetricsResult: MetricsResult = {
  task_id: 123,
  total_metrics: 32,
  healthy_count: 24,
  warning_count: 6,
  poor_count: 2,
  composite_score: 78,
  composite_grade: 'good',
  metric_categories: [
    { category_key: 'solvency', category_name: '偿债能力', count: 6 },
    { category_key: 'profitability', category_name: '盈利能力', count: 7 },
    { category_key: 'operation', category_name: '营运效率', count: 5 },
    { category_key: 'growth', category_name: '成长能力', count: 5 },
    { category_key: 'cashflow', category_name: '现金流', count: 4 },
    { category_key: 'debt', category_name: '债务结构', count: 5 },
  ],
  category_scores: {
    profitability: { score: 85, grade: 'excellent', label: '优秀' },
    solvency: { score: 75, grade: 'good', label: '良好' },
    operation: { score: 68, grade: 'normal', label: '一般' },
    growth: { score: 90, grade: 'excellent', label: '优秀' },
    cashflow: { score: 82, grade: 'good', label: '良好' },
    structure: { score: 70, grade: 'normal', label: '一般' },
    debt: { score: 72, grade: 'good', label: '良好' },
  },
  metrics: [
    // 偿债能力
    { metric_id: 101, metric_code: 'CR', metric_name: '流动比率', metric_category: '偿债能力', metric_category_key: 'solvency', metric_value: 2.1, metric_unit: '倍', display_value: '2.10', trend: 5.0, trend_direction: 'up', health_status: 'good', health_score: 85 },
    { metric_id: 102, metric_code: 'QR', metric_name: '速动比率', metric_category: '偿债能力', metric_category_key: 'solvency', metric_value: 1.45, metric_unit: '倍', display_value: '1.45', trend: 3.6, trend_direction: 'up', health_status: 'good', health_score: 80 },
    { metric_id: 103, metric_code: 'CASH_RATIO', metric_name: '现金比率', metric_category: '偿债能力', metric_category_key: 'solvency', metric_value: 0.98, metric_unit: '倍', display_value: '0.98', trend: 12.5, trend_direction: 'up', health_status: 'good', health_score: 90 },
    { metric_id: 104, metric_code: 'ICR', metric_name: '利息保障倍数', metric_category: '偿债能力', metric_category_key: 'solvency', metric_value: 4.5, metric_unit: '倍', display_value: '4.50', trend: -2.2, trend_direction: 'down', health_status: 'normal', health_score: 70 },
    { metric_id: 105, metric_code: 'DEBT_RATIO', metric_name: '资产负债率', metric_category: '偿债能力', metric_category_key: 'solvency', metric_value: 55, metric_unit: '%', display_value: '55.00%', trend: -3.0, trend_direction: 'down', health_status: 'good', health_score: 78 },
    { metric_id: 106, metric_code: 'DEBT_EQUITY', metric_name: '产权比率', metric_category: '偿债能力', metric_category_key: 'solvency', metric_value: 1.22, metric_unit: '倍', display_value: '1.22', trend: -5.4, trend_direction: 'down', health_status: 'good', health_score: 82 },

    // 盈利能力
    { metric_id: 201, metric_code: 'ROE', metric_name: '净资产收益率', metric_category: '盈利能力', metric_category_key: 'profitability', metric_value: 18.5, metric_unit: '%', display_value: '18.50%', trend: 3.3, trend_direction: 'up', health_status: 'good', health_score: 92 },
    { metric_id: 202, metric_code: 'ROA', metric_name: '总资产收益率', metric_category: '盈利能力', metric_category_key: 'profitability', metric_value: 8.2, metric_unit: '%', display_value: '8.20%', trend: 1.5, trend_direction: 'up', health_status: 'good', health_score: 85 },
    { metric_id: 203, metric_code: 'NPM', metric_name: '销售净利率', metric_category: '盈利能力', metric_category_key: 'profitability', metric_value: 12.3, metric_unit: '%', display_value: '12.30%', trend: 1.8, trend_direction: 'up', health_status: 'good', health_score: 88 },
    { metric_id: 204, metric_code: 'GPM', metric_name: '销售毛利率', metric_category: '盈利能力', metric_category_key: 'profitability', metric_value: 35.2, metric_unit: '%', display_value: '35.20%', trend: 2.4, trend_direction: 'up', health_status: 'good', health_score: 80 },
    { metric_id: 205, metric_code: 'OPEX_RATIO', metric_name: '期间费用率', metric_category: '盈利能力', metric_category_key: 'profitability', metric_value: 12.6, metric_unit: '%', display_value: '12.60%', trend: -0.8, trend_direction: 'down', health_status: 'good', health_score: 85 },
    { metric_id: 206, metric_code: 'EBITDA_M', metric_name: 'EBITDA率', metric_category: '盈利能力', metric_category_key: 'profitability', metric_value: 18.5, metric_unit: '%', display_value: '18.50%', trend: 2.1, trend_direction: 'up', health_status: 'good', health_score: 82 },
    { metric_id: 207, metric_code: 'EPS', metric_name: '每股收益', metric_category: '盈利能力', metric_category_key: 'profitability', metric_value: 1.85, metric_unit: '元/股', display_value: '1.85', trend: 15.6, trend_direction: 'up', health_status: 'good', health_score: 90 },

    // 营运效率
    { metric_id: 301, metric_code: 'AR_TURNOVER', metric_name: '应收账款周转率', metric_category: '营运效率', metric_category_key: 'operation', metric_value: 8.5, metric_unit: '次', display_value: '8.50', trend: 0.5, trend_direction: 'up', health_status: 'good', health_score: 78 },
    { metric_id: 302, metric_code: 'AR_DAYS', metric_name: '应收账款周转天数', metric_category: '营运效率', metric_category_key: 'operation', metric_value: 42.4, metric_unit: '天', display_value: '42.4', trend: -2.3, trend_direction: 'down', health_status: 'good', health_score: 76 },
    { metric_id: 303, metric_code: 'INV_TURNOVER', metric_name: '存货周转率', metric_category: '营运效率', metric_category_key: 'operation', metric_value: 5.2, metric_unit: '次', display_value: '5.20', trend: -0.3, trend_direction: 'down', health_status: 'warning', health_score: 55 },
    { metric_id: 304, metric_code: 'INV_DAYS', metric_name: '存货周转天数', metric_category: '营运效率', metric_category_key: 'operation', metric_value: 69.2, metric_unit: '天', display_value: '69.2', trend: 4.2, trend_direction: 'up', health_status: 'warning', health_score: 52 },
    { metric_id: 305, metric_code: 'TAT', metric_name: '总资产周转率', metric_category: '营运效率', metric_category_key: 'operation', metric_value: 0.68, metric_unit: '次', display_value: '0.68', trend: 0.05, trend_direction: 'up', health_status: 'normal', health_score: 68 },

    // 成长能力
    { metric_id: 401, metric_code: 'REV_GROWTH', metric_name: '营业收入增长率', metric_category: '成长能力', metric_category_key: 'growth', metric_value: 25.0, metric_unit: '%', display_value: '25.00%', trend: 5.0, trend_direction: 'up', health_status: 'good', health_score: 95 },
    { metric_id: 402, metric_code: 'NP_GROWTH', metric_name: '净利润增长率', metric_category: '成长能力', metric_category_key: 'growth', metric_value: 32.5, metric_unit: '%', display_value: '32.50%', trend: 8.5, trend_direction: 'up', health_status: 'good', health_score: 96 },
    { metric_id: 403, metric_code: 'TA_GROWTH', metric_name: '总资产增长率', metric_category: '成长能力', metric_category_key: 'growth', metric_value: 12.0, metric_unit: '%', display_value: '12.00%', trend: 2.0, trend_direction: 'up', health_status: 'good', health_score: 82 },
    { metric_id: 404, metric_code: 'OP_GROWTH', metric_name: '营业利润增长率', metric_category: '成长能力', metric_category_key: 'growth', metric_value: 28.0, metric_unit: '%', display_value: '28.00%', trend: 6.5, trend_direction: 'up', health_status: 'good', health_score: 90 },
    { metric_id: 405, metric_code: 'EPS_GROWTH', metric_name: '每股收益增长率', metric_category: '成长能力', metric_category_key: 'growth', metric_value: 15.6, metric_unit: '%', display_value: '15.60%', trend: 3.2, trend_direction: 'up', health_status: 'good', health_score: 85 },

    // 现金流
    { metric_id: 501, metric_code: 'OCF', metric_name: '经营活动现金流净额', metric_category: '现金流', metric_category_key: 'cashflow', metric_value: 450, metric_unit: '万元', display_value: '450.00', trend: 18.4, trend_direction: 'up', health_status: 'good', health_score: 90 },
    { metric_id: 502, metric_code: 'OCF_NP', metric_name: '经营现金流/净利润', metric_category: '现金流', metric_category_key: 'cashflow', metric_value: 1.22, metric_unit: '倍', display_value: '1.22', trend: 0.05, trend_direction: 'up', health_status: 'good', health_score: 88 },
    { metric_id: 503, metric_code: 'FCF', metric_name: '自由现金流', metric_category: '现金流', metric_category_key: 'cashflow', metric_value: 280, metric_unit: '万元', display_value: '280.00', trend: 22.0, trend_direction: 'up', health_status: 'good', health_score: 85 },
    { metric_id: 504, metric_code: 'CASH_RATIO_OP', metric_name: '现金流动负债比', metric_category: '现金流', metric_category_key: 'cashflow', metric_value: 29.6, metric_unit: '%', display_value: '29.60%', trend: 4.2, trend_direction: 'up', health_status: 'good', health_score: 78 },

    // 债务结构
    { metric_id: 601, metric_code: 'CURRENT_DEBT_RATIO', metric_name: '流动负债占比', metric_category: '债务结构', metric_category_key: 'debt', metric_value: 55.3, metric_unit: '%', display_value: '55.30%', trend: -2.1, trend_direction: 'down', health_status: 'normal', health_score: 68 },
    { metric_id: 602, metric_code: 'LONG_DEBT_RATIO', metric_name: '长期负债占比', metric_category: '债务结构', metric_category_key: 'debt', metric_value: 44.7, metric_unit: '%', display_value: '44.70%', trend: 2.1, trend_direction: 'up', health_status: 'normal', health_score: 70 },
    { metric_id: 603, metric_code: 'FINANCIAL_LEVERAGE', metric_name: '财务杠杆系数', metric_category: '债务结构', metric_category_key: 'debt', metric_value: 1.82, metric_unit: '倍', display_value: '1.82', trend: -0.08, trend_direction: 'down', health_status: 'normal', health_score: 72 },
    { metric_id: 604, metric_code: 'EQUITY_MULTIPLIER', metric_name: '权益乘数', metric_category: '债务结构', metric_category_key: 'debt', metric_value: 2.22, metric_unit: '倍', display_value: '2.22', trend: -0.15, trend_direction: 'down', health_status: 'good', health_score: 75 },
    { metric_id: 605, metric_code: 'INT_BURDEN', metric_name: '利息负担率', metric_category: '债务结构', metric_category_key: 'debt', metric_value: 4.2, metric_unit: '%', display_value: '4.20%', trend: 0.3, trend_direction: 'up', health_status: 'good', health_score: 80 },
  ],
};

// 指标详情
export const mockMetricDetail: MetricDetail = {
  metric_id: 201,
  metric_code: 'ROE',
  metric_name: '净资产收益率',
  metric_category: '盈利能力',
  metric_value: 18.5,
  metric_unit: '%',
  display_value: '18.50%',
  formula: 'ROE = 净利润 / 平均净资产 × 100%',
  description: '净资产收益率（Return on Equity，简称ROE）是净利润与平均股东权益的百分比，是公司税后利润除以净资产得到的百分比率，该指标反映股东权益的收益水平，用以衡量公司运用自有资本的效率。指标值越高，说明投资带来的收益越高。',
  trend_data: [
    { period: '2021', value: 12.5 },
    { period: '2022', value: 14.2 },
    { period: '2023', value: 15.2 },
    { period: '2024', value: 15.2 },
    { period: '2025', value: 18.5 },
  ],
  formula_desc: 'ROE = 净利润 / 平均净资产 × 100%',
  calculation_process: {
    formula: 'ROE = 净利润 / 平均净资产 × 100%',
    input_values: {
      net_profit: { value: 3700000, display: '370.00万元', source: { type: 'parsed', subject: '净利润', statement: '利润表', cell: 'C30', line_no: '30' } },
      avg_equity: { value: 20000000, display: '2,000.00万元', source: { type: 'calculated', subject: '平均净资产', statement: '资产负债表', cell: '', line_no: '' } },
    },
    calculation_steps: [
      { step_no: 1, description: '获取净利润', formula: '净利润 = 3,700,000', result: 3700000 },
      { step_no: 2, description: '计算平均净资产', formula: '(期初净资产 + 期末净资产) / 2 = (18,500,000 + 21,500,000) / 2', result: 20000000 },
      { step_no: 3, description: '计算ROE', formula: '3,700,000 / 20,000,000 × 100%', result: 18.5 },
    ],
  },
  trend_comparison: {
    current: 18.5,
    previous: 15.2,
    yoy_change: 3.3,
    industry_avg: 12.0,
    evaluation: '远高于行业平均水平，盈利能力优秀',
  },
  source_citations: [
    { citation_id: 3, citation_no: '[3]', description: '利润表-净利润，第30行' },
    { citation_id: 5, citation_no: '[5]', description: '资产负债表-所有者权益合计' },
  ],
};
