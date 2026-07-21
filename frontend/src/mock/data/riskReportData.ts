import type { RiskReportOverview, RiskReportDetail, EnterpriseBasicInfo, RiskReportItem } from '@/types';

// 企业基本信息
export const mockEnterpriseInfo: EnterpriseBasicInfo = {
  enterprise_name: '华鑫科技有限公司',
  enterprise_type: '有限责任公司',
  industry: '信息技术服务业',
  registered_capital: '5,000万元',
  report_period: '2024年度',
  currency_unit: '人民币元',
  report_date: '2025-03-15',
};

// 风险分析报告概览
export const mockRiskReportOverview: RiskReportOverview = {
  report_id: 1,
  enterprise_info: mockEnterpriseInfo,
  report_title: '企业财务风险分析报告',
  generated_at: '2025-03-15 14:30:25',
  total_risk_count: 12,
  high_risk_count: 2,
  medium_risk_count: 5,
  warning_risk_count: 5,
  overall_level: 'medium',
  risk_summary: [
    {
      category_code: 'indicator',
      category_name: '财务指标风险',
      total_count: 10,
      high_count: 2,
      medium_count: 4,
      warning_count: 4,
      normal_count: 0,
      overall_level: 'medium',
    },
    {
      category_code: 'articulation',
      category_name: '勾稽校验风险',
      total_count: 8,
      high_count: 0,
      medium_count: 1,
      warning_count: 1,
      normal_count: 6,
      overall_level: 'warning',
    },
    {
      category_code: 'data_quality',
      category_name: '数据质量风险',
      total_count: 4,
      high_count: 0,
      medium_count: 0,
      warning_count: 2,
      normal_count: 2,
      overall_level: 'warning',
    },
    {
      category_code: 'comprehensive',
      category_name: '综合风险评估',
      total_count: 1,
      high_count: 0,
      medium_count: 1,
      warning_count: 0,
      normal_count: 0,
      overall_level: 'medium',
    },
  ],
  overall_analysis:
    '经综合分析，华鑫科技有限公司2024年度财务风险等级为"中等"。企业整体经营状况尚可，但存在部分值得关注的财务风险点：偿债能力指标偏弱，流动比率低于行业平均水平；应收账款周转效率下降，营运资金占用增加；勾稽关系基本正常，但存在一处利润表与现金流量表的匹配差异。建议重点关注流动性管理和应收账款回收情况。',
  key_risks: [
    '流动比率1.12，低于行业安全线1.5，短期偿债压力较大',
    '资产负债率68.5%，处于较高水平，财务杠杆偏高',
    '应收账款周转率下降23%，回款周期明显拉长',
    '经营现金流与净利润匹配度偏低，盈利质量有待提升',
  ],
};

// 风险分析报告详情
export const mockRiskReportDetail: RiskReportDetail = {
  report_id: 1,
  enterprise_info: mockEnterpriseInfo,
  report_title: '企业财务风险分析报告',
  generated_at: '2025-03-15 14:30:25',
  overall_level: 'medium',
  total_risk_count: 12,
  categories: [
    {
      category_code: 'indicator',
      category_no: 'NO.1',
      category_name: '财务指标风险',
      description:
        '基于企业财务报表数据，从盈利能力、偿债能力、营运能力、成长能力四个维度进行风险识别与评估。',
      overall_level: 'medium',
      total_count: 10,
      sub_categories: [
        {
          sub_code: 'profitability',
          sub_name: '盈利能力风险',
          risk_count: 3,
          overall_level: 'warning',
          items: [
            {
              item_id: 1,
              item_code: 'gross_margin',
              item_name: '毛利率分析',
              sub_category_name: '盈利能力风险',
              risk_level: 'warning',
              description: '毛利率反映企业产品或服务的盈利能力，是企业利润的基础。',
              analysis_text:
                '华鑫科技2024年度毛利率为32.5%，较上年下降2.8个百分点，低于行业平均水平35%。毛利率下滑主要系市场竞争加剧导致产品价格下调，以及原材料成本上升所致。虽然毛利率仍处于合理区间，但持续下降趋势需引起关注。',
              data_rows: [
                {
                  label: '本期毛利率',
                  value: '32.5%',
                  reference: '≥35%',
                  level: 'warning',
                  deviation: '低于行业均值2.5pct',
                },
                {
                  label: '上期毛利率',
                  value: '35.3%',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '同比变动',
                  value: '-2.8pct',
                  reference: '±2pct以内',
                  level: 'warning',
                  deviation: '降幅超出正常范围',
                },
                {
                  label: '行业平均',
                  value: '35.0%',
                  reference: '—',
                  level: 'normal',
                },
              ],
              risk_tips:
                '毛利率持续下滑可能压缩企业盈利空间，影响净利润表现。需关注成本控制能力和产品定价策略。',
              suggestions: [
                '优化产品结构，提升高毛利产品占比',
                '加强供应链管理，降低采购成本',
                '评估产品定价策略，考虑适当提价',
              ],
            },
            {
              item_id: 2,
              item_code: 'net_margin',
              item_name: '净利率分析',
              sub_category_name: '盈利能力风险',
              risk_level: 'medium',
              description: '净利率反映企业最终的盈利能力，是衡量企业经营效益的核心指标。',
              analysis_text:
                '华鑫科技2024年度净利率为6.8%，较上年下降3.2个百分点，低于行业平均水平8.5%。净利率下降幅度大于毛利率，说明期间费用控制也存在压力，尤其是研发投入和销售费用增长较快。',
              data_rows: [
                {
                  label: '本期净利率',
                  value: '6.8%',
                  reference: '≥8%',
                  level: 'medium',
                  deviation: '低于行业均值1.7pct',
                },
                {
                  label: '上期净利率',
                  value: '10.0%',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '同比变动',
                  value: '-3.2pct',
                  reference: '±2pct以内',
                  level: 'high',
                  deviation: '降幅超出正常范围',
                },
                {
                  label: '行业平均',
                  value: '8.5%',
                  reference: '—',
                  level: 'normal',
                },
              ],
              risk_tips:
                '净利率大幅下滑表明企业盈利能力正在减弱，若持续恶化可能影响企业的持续经营能力。',
              suggestions: [
                '加强费用预算管理，控制期间费用增长',
                '优化人员结构，提升人均产出效率',
                '评估研发投入的投入产出比',
              ],
            },
            {
              item_id: 3,
              item_code: 'roe',
              item_name: '净资产收益率（ROE）',
              sub_category_name: '盈利能力风险',
              risk_level: 'warning',
              description: 'ROE反映股东权益的收益水平，衡量企业运用自有资本的效率。',
              analysis_text:
                '华鑫科技2024年度ROE为8.2%，较上年下降5.6个百分点。ROE下降主要受净利率下滑影响，同时资产周转率也有所下降。目前ROE水平略高于资金成本，但已接近警戒线。',
              data_rows: [
                {
                  label: '本期ROE',
                  value: '8.2%',
                  reference: '≥10%',
                  level: 'warning',
                  deviation: '低于预期1.8pct',
                },
                {
                  label: '上期ROE',
                  value: '13.8%',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '同比变动',
                  value: '-5.6pct',
                  reference: '±3pct以内',
                  level: 'medium',
                  deviation: '降幅较大',
                },
              ],
              risk_tips:
                'ROE持续低于行业平均水平可能降低企业对投资者的吸引力，影响融资能力。',
              suggestions: [
                '提升资产运营效率，加快资产周转',
                '优化资本结构，合理使用财务杠杆',
                '聚焦核心业务，剥离低效资产',
              ],
            },
          ],
        },
        {
          sub_code: 'solvency',
          sub_name: '偿债能力风险',
          risk_count: 3,
          overall_level: 'high',
          items: [
            {
              item_id: 4,
              item_code: 'current_ratio',
              item_name: '流动比率分析',
              sub_category_name: '偿债能力风险',
              risk_level: 'high',
              description:
                '流动比率衡量企业短期偿债能力，反映流动资产对流动负债的保障程度。',
              analysis_text:
                '华鑫科技2024年末流动比率为1.12，远低于行业安全水平1.5，也低于上年同期的1.35。流动比率持续下降主要系短期借款增加和应付账款账期缩短所致。企业短期偿债压力较大，存在一定的流动性风险。',
              data_rows: [
                {
                  label: '本期流动比率',
                  value: '1.12',
                  reference: '≥1.5',
                  level: 'high',
                  deviation: '低于安全线0.38',
                },
                {
                  label: '上期流动比率',
                  value: '1.35',
                  reference: '—',
                  level: 'warning',
                },
                {
                  label: '流动资产',
                  value: '8,450万元',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '流动负债',
                  value: '7,545万元',
                  reference: '—',
                  level: 'normal',
                },
              ],
              risk_tips:
                '流动比率偏低意味着企业短期偿债能力较弱，若遇到集中付款或回款延迟，可能出现资金链紧张的风险。',
              suggestions: [
                '优化债务结构，增加长期负债比例',
                '加快应收账款回收，提高现金储备',
                '与供应商协商延长付款周期',
                '合理安排资金计划，预留安全垫',
              ],
            },
            {
              item_id: 5,
              item_code: 'debt_ratio',
              item_name: '资产负债率分析',
              sub_category_name: '偿债能力风险',
              risk_level: 'medium',
              description:
                '资产负债率反映企业长期偿债能力和财务杠杆水平，衡量企业总资产中有多少是通过负债筹集的。',
              analysis_text:
                '华鑫科技2024年末资产负债率为68.5%，较上年上升5.2个百分点，高于行业平均水平55%。资产负债率偏高主要系企业为扩大生产规模增加了银行借款。虽然目前仍在可控范围内，但财务杠杆偏高增加了企业的财务风险。',
              data_rows: [
                {
                  label: '本期资产负债率',
                  value: '68.5%',
                  reference: '≤60%',
                  level: 'medium',
                  deviation: '高于警戒线8.5pct',
                },
                {
                  label: '上期资产负债率',
                  value: '63.3%',
                  reference: '—',
                  level: 'warning',
                },
                {
                  label: '负债总额',
                  value: '12,330万元',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '资产总额',
                  value: '17,996万元',
                  reference: '—',
                  level: 'normal',
                },
              ],
              risk_tips:
                '资产负债率偏高增加了企业的财务费用负担，也降低了企业抵御市场风险的能力。若经营状况恶化，可能面临偿债困难。',
              suggestions: [
                '适当降低负债规模，优化资本结构',
                '增加股权融资，降低财务杠杆',
                '提高盈利水平，通过内部积累降低负债率',
              ],
            },
            {
              item_id: 6,
              item_code: 'interest_coverage',
              item_name: '利息保障倍数',
              sub_category_name: '偿债能力风险',
              risk_level: 'warning',
              description:
                '利息保障倍数衡量企业经营利润对利息费用的保障程度，是评估长期偿债能力的重要指标。',
              analysis_text:
                '华鑫科技2024年度利息保障倍数为2.8倍，较上年下降1.5倍，低于行业平均水平4倍。利息保障倍数下降主要系息税前利润减少和利息支出增加共同影响。目前利息保障水平尚可，但下降趋势需警惕。',
              data_rows: [
                {
                  label: '本期利息保障倍数',
                  value: '2.8倍',
                  reference: '≥3倍',
                  level: 'warning',
                  deviation: '略低于安全线',
                },
                {
                  label: '上期利息保障倍数',
                  value: '4.3倍',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '息税前利润',
                  value: '1,260万元',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '利息费用',
                  value: '450万元',
                  reference: '—',
                  level: 'normal',
                },
              ],
              risk_tips:
                '利息保障倍数持续下降可能影响企业的债务融资能力和信用评级，增加融资成本。',
              suggestions: [
                '提升盈利水平，增加息税前利润',
                '优化债务结构，降低融资成本',
                '考虑置换高息债务',
              ],
            },
          ],
        },
        {
          sub_code: 'operation',
          sub_name: '营运能力风险',
          risk_count: 2,
          overall_level: 'medium',
          items: [
            {
              item_id: 7,
              item_code: 'ar_turnover',
              item_name: '应收账款周转率',
              sub_category_name: '营运能力风险',
              risk_level: 'medium',
              description:
                '应收账款周转率衡量企业应收账款回收速度，反映企业营运资金管理效率。',
              analysis_text:
                '华鑫科技2024年度应收账款周转率为4.2次，较上年下降1.3次，低于行业平均水平5.5次。应收账款周转效率下降导致回款周期从68天拉长至87天，营运资金占用明显增加。需关注客户信用管理和账款催收工作。',
              data_rows: [
                {
                  label: '本期周转率',
                  value: '4.2次',
                  reference: '≥5次',
                  level: 'medium',
                  deviation: '低于行业均值1.3次',
                },
                {
                  label: '上期周转率',
                  value: '5.5次',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '本期周转天数',
                  value: '87天',
                  reference: '≤72天',
                  level: 'medium',
                  deviation: '多15天',
                },
                {
                  label: '应收账款余额',
                  value: '3,850万元',
                  reference: '—',
                  level: 'normal',
                },
              ],
              risk_tips:
                '应收账款周转效率下降不仅占用营运资金，还增加了坏账风险，可能影响企业现金流状况。',
              suggestions: [
                '加强客户信用评估，严格控制信用额度',
                '完善账款催收机制，缩短回款周期',
                '考虑应收账款保理或贴现，加快资金回笼',
                '对逾期客户采取更严厉的收款措施',
              ],
            },
            {
              item_id: 8,
              item_code: 'inventory_turnover',
              item_name: '存货周转率',
              sub_category_name: '营运能力风险',
              risk_level: 'warning',
              description: '存货周转率衡量企业存货周转速度，反映存货管理水平和销售能力。',
              analysis_text:
                '华鑫科技2024年度存货周转率为3.8次，较上年下降0.5次，略低于行业平均水平4.2次。存货周转放缓主要系部分产品销售不及预期导致库存积压。目前存货水平尚在可控范围，但需关注滞销风险。',
              data_rows: [
                {
                  label: '本期周转率',
                  value: '3.8次',
                  reference: '≥4次',
                  level: 'warning',
                  deviation: '略低于行业均值',
                },
                {
                  label: '上期周转率',
                  value: '4.3次',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '本期周转天数',
                  value: '96天',
                  reference: '≤90天',
                  level: 'warning',
                  deviation: '多6天',
                },
                {
                  label: '存货余额',
                  value: '2,680万元',
                  reference: '—',
                  level: 'normal',
                },
              ],
              risk_tips:
                '存货周转放缓可能导致存货跌价损失增加，同时占用企业营运资金，影响资金使用效率。',
              suggestions: [
                '优化库存管理，实行精细化库存控制',
                '加强销售预测准确性，减少盲目生产',
                '对滞销产品制定促销清库方案',
                '推行JIT生产模式，降低库存水平',
              ],
            },
          ],
        },
        {
          sub_code: 'growth',
          sub_name: '成长能力风险',
          risk_count: 2,
          overall_level: 'warning',
          items: [
            {
              item_id: 9,
              item_code: 'revenue_growth',
              item_name: '营业收入增长率',
              sub_category_name: '成长能力风险',
              risk_level: 'warning',
              description: '营业收入增长率衡量企业销售收入的增长速度，反映企业市场拓展能力。',
              analysis_text:
                '华鑫科技2024年度营业收入为16,200万元，同比增长5.2%，增速较上年下降8.5个百分点，低于行业平均增长率8%。收入增速放缓主要系市场竞争加剧和核心产品需求疲软所致。企业成长动能有所减弱。',
              data_rows: [
                {
                  label: '本期增长率',
                  value: '5.2%',
                  reference: '≥8%',
                  level: 'warning',
                  deviation: '低于行业均值2.8pct',
                },
                {
                  label: '上期增长率',
                  value: '13.7%',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '本期营业收入',
                  value: '16,200万元',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '上期营业收入',
                  value: '15,400万元',
                  reference: '—',
                  level: 'normal',
                },
              ],
              risk_tips:
                '收入增速持续下滑可能影响企业的市场地位和长期发展潜力，需警惕增长乏力风险。',
              suggestions: [
                '加大市场开拓力度，拓展新客户和新区域',
                '加快新产品研发和上市节奏',
                '优化产品结构，培育新的增长点',
                '考虑通过并购整合实现外延式增长',
              ],
            },
            {
              item_id: 10,
              item_code: 'profit_growth',
              item_name: '净利润增长率',
              sub_category_name: '成长能力风险',
              risk_level: 'medium',
              description: '净利润增长率衡量企业净利润的增长速度，反映企业盈利能力的变化趋势。',
              analysis_text:
                '华鑫科技2024年度净利润为1,098万元，同比下降24.2%，远低于行业平均增长率5%。净利润出现负增长主要系毛利率下降和费用增加双重影响。利润下滑幅度较大，需引起高度重视。',
              data_rows: [
                {
                  label: '本期增长率',
                  value: '-24.2%',
                  reference: '≥5%',
                  level: 'high',
                  deviation: '远低于行业均值',
                },
                {
                  label: '上期增长率',
                  value: '8.5%',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '本期净利润',
                  value: '1,098万元',
                  reference: '—',
                  level: 'normal',
                },
                {
                  label: '上期净利润',
                  value: '1,450万元',
                  reference: '—',
                  level: 'normal',
                },
              ],
              risk_tips:
                '净利润大幅下滑不仅影响企业的积累和发展能力，还可能影响企业的偿债能力和投资者信心。',
              suggestions: [
                '实施成本控制计划，压降各项费用',
                '提升产品毛利率，改善盈利结构',
                '优化资源配置，聚焦高盈利业务',
                '建立利润预警机制，及时采取应对措施',
              ],
            },
          ],
        },
      ],
    },
    {
      category_code: 'articulation',
      category_no: 'NO.2',
      category_name: '勾稽校验风险',
      description:
        '对财务报表内部及报表之间的勾稽关系进行校验，识别数据不一致或计算错误。',
      overall_level: 'warning',
      total_count: 8,
      sub_categories: [
        {
          sub_code: 'balance_sheet',
          sub_name: '资产负债表校验',
          risk_count: 2,
          overall_level: 'normal',
          items: [
            {
              item_id: 11,
              item_code: 'bs_balance',
              item_name: '资产负债表平衡校验',
              sub_category_name: '资产负债表校验',
              risk_level: 'normal',
              description: '验证"资产=负债+所有者权益"这一基本会计恒等式是否成立。',
              analysis_text:
                '经校验，华鑫科技2024年末资产负债表平衡关系成立。资产总额17,996万元，负债总额12,330万元，所有者权益总额5,666万元，资产总额等于负债与所有者权益之和，差异率为0。',
              data_rows: [
                {
                  label: '资产总额',
                  value: '17,996万元',
                  level: 'normal',
                },
                {
                  label: '负债总额',
                  value: '12,330万元',
                  level: 'normal',
                },
                {
                  label: '所有者权益总额',
                  value: '5,666万元',
                  level: 'normal',
                },
                {
                  label: '平衡差异',
                  value: '0万元',
                  reference: '=0',
                  level: 'normal',
                },
                {
                  label: '差异率',
                  value: '0.00%',
                  reference: '<0.1%',
                  level: 'normal',
                },
              ],
              risk_tips: '资产负债表平衡关系正常，无数据不一致问题。',
              suggestions: [],
            },
            {
              item_id: 12,
              item_code: 'bs_subtotal',
              item_name: '流动资产与非流动资产合计校验',
              sub_category_name: '资产负债表校验',
              risk_level: 'normal',
              description: '验证资产类各项目加总是否等于资产总额。',
              analysis_text:
                '经校验，流动资产合计8,450万元，非流动资产合计9,546万元，两者之和为17,996万元，与资产总额一致。负债及权益类项目加总也验证通过。',
              data_rows: [
                {
                  label: '流动资产合计',
                  value: '8,450万元',
                  level: 'normal',
                },
                {
                  label: '非流动资产合计',
                  value: '9,546万元',
                  level: 'normal',
                },
                {
                  label: '资产总计',
                  value: '17,996万元',
                  reference: '17,996万元',
                  level: 'normal',
                },
                {
                  label: '校验结果',
                  value: '通过',
                  level: 'normal',
                },
              ],
              risk_tips: '资产负债表内部加总关系正常。',
              suggestions: [],
            },
          ],
        },
        {
          sub_code: 'income_statement',
          sub_name: '利润表校验',
          risk_count: 2,
          overall_level: 'normal',
          items: [
            {
              item_id: 13,
              item_code: 'is_structure',
              item_name: '利润表内部平衡校验',
              sub_category_name: '利润表校验',
              risk_level: 'normal',
              description: '验证利润表各项目之间的计算关系是否正确。',
              analysis_text:
                '经校验，利润表内部计算关系正确。营业收入16,200万元，扣除营业成本、税金及附加、期间费用等后，营业利润为1,260万元，加上营业外收支后利润总额为1,220万元，扣除所得税费用后净利润为1,098万元，计算过程无误。',
              data_rows: [
                {
                  label: '营业收入',
                  value: '16,200万元',
                  level: 'normal',
                },
                {
                  label: '营业利润',
                  value: '1,260万元',
                  reference: '计算验证通过',
                  level: 'normal',
                },
                {
                  label: '利润总额',
                  value: '1,220万元',
                  reference: '计算验证通过',
                  level: 'normal',
                },
                {
                  label: '净利润',
                  value: '1,098万元',
                  reference: '计算验证通过',
                  level: 'normal',
                },
              ],
              risk_tips: '利润表内部计算关系正常。',
              suggestions: [],
            },
            {
              item_id: 14,
              item_code: 'is_retained_earnings',
              item_name: '未分配利润勾稽校验',
              sub_category_name: '利润表校验',
              risk_level: 'warning',
              description: '验证利润表净利润与资产负债表未分配利润变动的勾稽关系。',
              analysis_text:
                '经校验，本期净利润1,098万元，提取盈余公积109.8万元，宣告分配股利500万元，未分配利润增加额应为488.2万元。但资产负债表中未分配利润期初2,850万元，期末3,320万元，实际增加470万元，差异18.2万元，差异率3.7%。差异原因可能系以前年度损益调整或其他权益变动所致，建议核实。',
              data_rows: [
                {
                  label: '本期净利润',
                  value: '1,098万元',
                  level: 'normal',
                },
                {
                  label: '提取盈余公积',
                  value: '109.8万元',
                  level: 'normal',
                },
                {
                  label: '分配股利',
                  value: '500万元',
                  level: 'normal',
                },
                {
                  label: '未分配利润理论增加额',
                  value: '488.2万元',
                  level: 'normal',
                },
                {
                  label: '未分配利润实际增加额',
                  value: '470万元',
                  reference: '488.2万元',
                  level: 'warning',
                  deviation: '差异18.2万元',
                },
              ],
              risk_tips:
                '未分配利润勾稽存在小额差异，可能是以前年度损益调整或其他权益变动导致，建议核实差异原因。',
              suggestions: [
                '检查是否存在以前年度损益调整事项',
                '核实所有者权益其他变动项目',
                '查阅审计报告或财务报表附注说明',
              ],
            },
          ],
        },
        {
          sub_code: 'cash_flow',
          sub_name: '现金流量表校验',
          risk_count: 2,
          overall_level: 'medium',
          items: [
            {
              item_id: 15,
              item_code: 'cf_cash_equivalent',
              item_name: '货币资金与现金流量表勾稽',
              sub_category_name: '现金流量表校验',
              risk_level: 'normal',
              description: '验证资产负债表货币资金变动与现金流量表现金净增加额的勾稽关系。',
              analysis_text:
                '经校验，资产负债表货币资金期初1,250万元，期末1,380万元，本期增加130万元。现金流量表现金及现金等价物净增加额为130万元，两者一致，勾稽关系正常。',
              data_rows: [
                {
                  label: '货币资金期初余额',
                  value: '1,250万元',
                  level: 'normal',
                },
                {
                  label: '货币资金期末余额',
                  value: '1,380万元',
                  level: 'normal',
                },
                {
                  label: '货币资金变动额',
                  value: '+130万元',
                  reference: '现金净增加额',
                  level: 'normal',
                },
                {
                  label: '现金净增加额',
                  value: '+130万元',
                  reference: '130万元',
                  level: 'normal',
                },
                {
                  label: '校验结果',
                  value: '一致',
                  level: 'normal',
                },
              ],
              risk_tips: '货币资金与现金流量表勾稽关系正常。',
              suggestions: [],
            },
            {
              item_id: 16,
              item_code: 'cf_operating',
              item_name: '经营现金流与净利润匹配校验',
              sub_category_name: '现金流量表校验',
              risk_level: 'medium',
              description: '验证经营活动现金流量净额与净利润的匹配关系，评估盈利质量。',
              analysis_text:
                '经校验，本期净利润1,098万元，经营活动现金流量净额为685万元，经营现金流/净利润比率为0.62，低于正常水平0.8。该比率偏低主要系应收账款大幅增加和存货增加所致，说明盈利质量有待提升，利润中包含较多未实际收回的应收款项。',
              data_rows: [
                {
                  label: '净利润',
                  value: '1,098万元',
                  level: 'normal',
                },
                {
                  label: '经营活动现金流量净额',
                  value: '685万元',
                  level: 'normal',
                },
                {
                  label: '经营现金流/净利润比率',
                  value: '0.62',
                  reference: '≥0.8',
                  level: 'medium',
                  deviation: '低于正常水平',
                },
                {
                  label: '应收账款增加额',
                  value: '850万元',
                  level: 'normal',
                },
                {
                  label: '存货增加额',
                  value: '320万元',
                  level: 'normal',
                },
              ],
              risk_tips:
                '经营现金流低于净利润，说明企业盈利质量不高，账面利润中包含较多未收回的款项，存在坏账风险和现金流压力。',
              suggestions: [
                '加强应收账款管理，加快回款速度',
                '优化库存管理，减少资金占用',
                '关注经营性应收应付项目的变动',
                '评估收入确认政策的稳健性',
              ],
            },
          ],
        },
        {
          sub_code: 'cross_statement',
          sub_name: '跨表校验',
          risk_count: 2,
          overall_level: 'warning',
          items: [
            {
              item_id: 17,
              item_code: 'revenue_tax',
              item_name: '收入与税金匹配校验',
              sub_category_name: '跨表校验',
              risk_level: 'warning',
              description: '验证营业收入与增值税销项税额的匹配关系。',
              analysis_text:
                '经校验，营业收入16,200万元，按13%增值税率测算销项税额约2,106万元。实际销项税额1,950万元，差异156万元，差异率7.4%。差异原因可能系存在免税收入、低税率收入或视同销售等情况，建议结合具体业务核实。',
              data_rows: [
                {
                  label: '营业收入',
                  value: '16,200万元',
                  level: 'normal',
                },
                {
                  label: '测算销项税额（13%）',
                  value: '2,106万元',
                  level: 'normal',
                },
                {
                  label: '实际销项税额',
                  value: '1,950万元',
                  reference: '≈2,106万元',
                  level: 'warning',
                  deviation: '差异156万元（7.4%）',
                },
              ],
              risk_tips:
                '收入与销项税额存在一定差异，可能是正常的业务结构差异，也可能存在收入确认或税务申报问题，建议核实。',
              suggestions: [
                '核实是否存在免税或低税率业务',
                '检查收入确认与纳税义务发生时间差异',
                '核对增值税申报表与财务报表数据',
              ],
            },
            {
              item_id: 18,
              item_code: 'depreciation',
              item_name: '折旧与固定资产匹配校验',
              sub_category_name: '跨表校验',
              risk_level: 'normal',
              description: '验证固定资产折旧计提与固定资产原值的匹配关系。',
              analysis_text:
                '经校验，固定资产原值期初5,200万元，本期增加800万元，减少200万元，期末原值5,800万元。本期计提折旧420万元，综合折旧率约7.2%（按平均原值计算），处于合理区间（5%-10%），折旧计提正常。',
              data_rows: [
                {
                  label: '固定资产期初原值',
                  value: '5,200万元',
                  level: 'normal',
                },
                {
                  label: '本期增加',
                  value: '800万元',
                  level: 'normal',
                },
                {
                  label: '本期减少',
                  value: '200万元',
                  level: 'normal',
                },
                {
                  label: '本期折旧费用',
                  value: '420万元',
                  level: 'normal',
                },
                {
                  label: '综合折旧率',
                  value: '约7.2%',
                  reference: '5%-10%',
                  level: 'normal',
                },
              ],
              risk_tips: '折旧计提与固定资产规模匹配，处于合理区间。',
              suggestions: [],
            },
          ],
        },
      ],
    },
    {
      category_code: 'data_quality',
      category_no: 'NO.3',
      category_name: '数据质量风险',
      description:
        '从数据完整性、一致性、异常波动、行业偏离度等维度评估财务数据的质量和可靠性。',
      overall_level: 'warning',
      total_count: 4,
      sub_categories: [
        {
          sub_code: 'completeness',
          sub_name: '数据完整性',
          risk_count: 1,
          overall_level: 'normal',
          items: [
            {
              item_id: 19,
              item_code: 'statement_complete',
              item_name: '报表数据完整性检测',
              sub_category_name: '数据完整性',
              risk_level: 'normal',
              description: '检测财务报表核心科目是否完整，有无缺失关键数据。',
              analysis_text:
                '经检测，华鑫科技2024年度财务报表数据完整性良好。资产负债表、利润表、现金流量表三张主表完整，核心科目均有数据，无重大缺失项。报表附注信息基本完整。',
              data_rows: [
                {
                  label: '资产负债表',
                  value: '完整',
                  level: 'normal',
                },
                {
                  label: '利润表',
                  value: '完整',
                  level: 'normal',
                },
                {
                  label: '现金流量表',
                  value: '完整',
                  level: 'normal',
                },
                {
                  label: '核心科目覆盖率',
                  value: '98.5%',
                  reference: '≥95%',
                  level: 'normal',
                },
              ],
              risk_tips: '报表数据完整性良好，无重大数据缺失。',
              suggestions: [],
            },
          ],
        },
        {
          sub_code: 'consistency',
          sub_name: '跨期一致性',
          risk_count: 1,
          overall_level: 'normal',
          items: [
            {
              item_id: 20,
              item_code: 'period_consistency',
              item_name: '跨期数据一致性检测',
              sub_category_name: '跨期一致性',
              risk_level: 'normal',
              description: '检测本期期初数与上期期末数的一致性。',
              analysis_text:
                '经检测，本期资产负债表期初数与上期期末数一致，未发现数据不一致问题。所有者权益各项目期初余额也与上期期末数对应一致。',
              data_rows: [
                {
                  label: '资产总额期初数',
                  value: '与上期期末一致',
                  level: 'normal',
                },
                {
                  label: '负债总额期初数',
                  value: '与上期期末一致',
                  level: 'normal',
                },
                {
                  label: '所有者权益期初数',
                  value: '与上期期末一致',
                  level: 'normal',
                },
                {
                  label: '一致性评分',
                  value: '100分',
                  reference: '≥90分',
                  level: 'normal',
                },
              ],
              risk_tips: '跨期数据一致性良好，无追溯调整导致的数据不一致。',
              suggestions: [],
            },
          ],
        },
        {
          sub_code: 'volatility',
          sub_name: '异常波动检测',
          risk_count: 1,
          overall_level: 'warning',
          items: [
            {
              item_id: 21,
              item_code: 'abnormal_fluctuation',
              item_name: '异常波动项目检测',
              sub_category_name: '异常波动检测',
              risk_level: 'warning',
              description: '检测财务报表项目同比变动是否超出正常波动范围。',
              analysis_text:
                '经检测，发现以下项目波动幅度较大（变动率超过30%）：\n1. 应收账款增长28.3%，高于收入增长率5.2%，需关注信用政策变化；\n2. 财务费用增长35.7%，主要系借款规模扩大导致利息支出增加；\n3. 销售费用增长22.5%，需评估费用投入的产出效果。',
              data_rows: [
                {
                  label: '应收账款增长率',
                  value: '28.3%',
                  reference: '≤20%',
                  level: 'warning',
                  deviation: '高于收入增速',
                },
                {
                  label: '财务费用增长率',
                  value: '35.7%',
                  reference: '≤20%',
                  level: 'warning',
                  deviation: '增长较快',
                },
                {
                  label: '销售费用增长率',
                  value: '22.5%',
                  reference: '≤20%',
                  level: 'warning',
                  deviation: '略超阈值',
                },
                {
                  label: '异常波动项目数',
                  value: '3项',
                  reference: '≤5项',
                  level: 'normal',
                },
              ],
              risk_tips:
                '部分项目波动较大，建议结合业务实际分析变动原因，评估是否存在异常情况。',
              suggestions: [
                '分析应收账款快速增长的原因及合理性',
                '评估财务费用增长对利润的影响',
                '检查销售费用投入的有效性',
              ],
            },
          ],
        },
        {
          sub_code: 'benchmark',
          sub_name: '行业基准偏离',
          risk_count: 1,
          overall_level: 'warning',
          items: [
            {
              item_id: 22,
              item_code: 'industry_deviation',
              item_name: '行业基准偏离度分析',
              sub_category_name: '行业基准偏离',
              risk_level: 'warning',
              description: '将企业核心指标与行业平均水平对比，识别显著偏离的指标。',
              analysis_text:
                '经与信息技术服务行业平均水平对比，华鑫科技以下指标偏离度较大：\n1. 资产负债率68.5%，高于行业均值55%，偏离24.5%；\n2. 流动比率1.12，低于行业均值1.5，偏离25.3%；\n3. 净利率6.8%，低于行业均值8.5%，偏离20%。\n整体偏离度处于中等水平，主要体现在偿债能力方面。',
              data_rows: [
                {
                  label: '资产负债率偏离度',
                  value: '+24.5%',
                  reference: '±15%以内',
                  level: 'medium',
                  deviation: '高于行业',
                },
                {
                  label: '流动比率偏离度',
                  value: '-25.3%',
                  reference: '±15%以内',
                  level: 'medium',
                  deviation: '低于行业',
                },
                {
                  label: '净利率偏离度',
                  value: '-20.0%',
                  reference: '±15%以内',
                  level: 'warning',
                  deviation: '低于行业',
                },
                {
                  label: '毛利率偏离度',
                  value: '-7.1%',
                  reference: '±15%以内',
                  level: 'normal',
                },
                {
                  label: '综合偏离评分',
                  value: '68分',
                  reference: '≥70分',
                  level: 'warning',
                },
              ],
              risk_tips:
                '企业在偿债能力和盈利能力方面与行业平均水平存在一定差距，竞争力有待提升。',
              suggestions: [
                '优化资本结构，降低资产负债率',
                '提升盈利能力，缩小与行业差距',
                '学习行业标杆企业的管理经验',
                '关注行业发展趋势，及时调整策略',
              ],
            },
          ],
        },
      ],
    },
    {
      category_code: 'comprehensive',
      category_no: 'NO.4',
      category_name: '综合风险评估',
      description: '基于以上各类风险分析，对企业整体财务风险进行综合评估和评级。',
      overall_level: 'medium',
      total_count: 1,
      sub_categories: [
        {
          sub_code: 'overall',
          sub_name: '综合评估',
          risk_count: 1,
          overall_level: 'medium',
          items: [
            {
              item_id: 23,
              item_code: 'health_score',
              item_name: '财务健康度综合评分',
              sub_category_name: '综合评估',
              risk_level: 'medium',
              description:
                '从盈利能力、偿债能力、营运能力、成长能力、现金流五个维度进行综合评分，评估企业整体财务健康状况。',
              analysis_text:
                '华鑫科技2024年度财务健康度综合得分为65.5分，等级为"中等"。各维度得分如下：\n- 盈利能力：62分（偏弱）—— 毛利率和净利率均有所下滑，盈利水平低于行业平均；\n- 偿债能力：58分（较弱）—— 流动比率偏低，资产负债率偏高，短期偿债压力较大；\n- 营运能力：68分（中等）—— 应收账款和存货周转效率有所下降，但仍在可控范围；\n- 成长能力：55分（较弱）—— 收入增速放缓，净利润出现负增长，成长动能不足；\n- 现金流：72分（良好）—— 现金流基本稳定，经营现金流虽低于净利润但仍为正。\n\n综合来看，企业目前财务状况总体可控，但偿债能力和盈利能力存在明显短板，需重点关注。',
              data_rows: [
                {
                  label: '综合得分',
                  value: '65.5分',
                  reference: '≥80分优秀/60-80中等/＜60较差',
                  level: 'medium',
                },
                {
                  label: '盈利能力得分',
                  value: '62分',
                  reference: '权重25%',
                  level: 'warning',
                },
                {
                  label: '偿债能力得分',
                  value: '58分',
                  reference: '权重25%',
                  level: 'medium',
                },
                {
                  label: '营运能力得分',
                  value: '68分',
                  reference: '权重20%',
                  level: 'warning',
                },
                {
                  label: '成长能力得分',
                  value: '55分',
                  reference: '权重15%',
                  level: 'medium',
                },
                {
                  label: '现金流得分',
                  value: '72分',
                  reference: '权重15%',
                  level: 'normal',
                },
              ],
              risk_tips:
                '企业财务健康度处于中等偏下水平，偿债能力和成长能力是主要短板。若不及时改善，可能影响企业的持续经营和融资能力。',
              suggestions: [
                '短期重点：优化债务结构，缓解短期偿债压力',
                '中期重点：提升盈利能力，控制成本费用',
                '长期重点：培育新的增长点，实现可持续发展',
                '持续关注：现金流状况，确保资金链安全',
              ],
            },
          ],
        },
      ],
    },
  ],
  overall_conclusion:
    '综上所述，华鑫科技有限公司2024年度财务风险等级为"中等"。企业目前经营状况总体稳定，但存在以下主要风险：一是偿债能力偏弱，流动比率偏低，短期偿债压力较大；二是盈利能力下滑，净利率大幅下降；三是营运效率下降，应收账款和存货周转放缓；四是成长动能不足，收入增速放缓，净利润负增长。建议企业重点关注流动性管理，加强成本费用控制，提升营运效率，并积极培育新的业务增长点。',
  improvement_suggestions: [
    '优化债务结构，增加长期融资比例，降低短期偿债压力',
    '加强应收账款管理，建立客户信用评估体系，加快资金回笼',
    '实施成本控制计划，压降非必要费用，提升盈利水平',
    '优化产品结构，加大研发投入，培育新的利润增长点',
    '完善现金流管理，建立资金预警机制，确保资金链安全',
    '加强存货管理，推行精益生产，降低库存水平',
  ],
};

// 风险分析报告列表
export const mockRiskReportList: RiskReportItem[] = [
  {
    report_id: 1,
    report_title: '企业财务风险分析报告',
    report_type: 'risk',
    report_type_name: '风险分析报告',
    enterprise_name: '华鑫科技有限公司',
    report_period: '2024年度',
    report_status: 'completed',
    total_risk_count: 23,
    high_risk_count: 2,
    overall_level: 'medium',
    category_count: 4,
    summary: '企业整体财务风险等级为中等，偿债能力偏弱，应收账款周转效率下降，建议重点关注流动性管理和应收账款回收情况。',
    generated_at: '2025-03-15 14:30:25',
  },
  {
    report_id: 2,
    report_title: '年度财务风险评估报告',
    report_type: 'risk',
    report_type_name: '风险分析报告',
    enterprise_name: '恒瑞医药股份有限公司',
    report_period: '2024年度',
    report_status: 'completed',
    total_risk_count: 18,
    high_risk_count: 1,
    overall_level: 'warning',
    category_count: 4,
    summary: '企业财务风险等级为需关注，整体经营状况良好，但存货周转率偏低，数据质量存在少量异常波动，需持续关注。',
    generated_at: '2025-03-10 09:15:42',
  },
  {
    report_id: 3,
    report_title: '季度风险监测报告',
    report_type: 'risk',
    report_type_name: '风险分析报告',
    enterprise_name: '蓝海新能源科技有限公司',
    report_period: '2025年Q1',
    report_status: 'completed',
    total_risk_count: 31,
    high_risk_count: 4,
    overall_level: 'high',
    category_count: 4,
    summary: '企业财务风险等级为高风险，资产负债率偏高，经营现金流紧张，多项指标偏离行业基准，建议立即采取措施改善财务状况。',
    generated_at: '2025-04-05 16:42:18',
  },
  {
    report_id: 4,
    report_title: '财务风险专项分析报告',
    report_type: 'risk',
    report_type_name: '风险分析报告',
    enterprise_name: '盛达智能制造有限公司',
    report_period: '2024年度',
    report_status: 'completed',
    total_risk_count: 15,
    high_risk_count: 0,
    overall_level: 'normal',
    category_count: 4,
    summary: '企业财务风险等级为正常，各项指标健康，勾稽关系准确，数据质量良好，整体财务状况稳健。',
    generated_at: '2025-02-28 11:20:33',
  },
  {
    report_id: 5,
    report_title: '风险分析报告（生成中）',
    report_type: 'risk',
    report_type_name: '风险分析报告',
    enterprise_name: '星辰文化传媒有限公司',
    report_period: '2024年度',
    report_status: 'generating',
    total_risk_count: 0,
    high_risk_count: 0,
    overall_level: 'normal',
    category_count: 4,
    summary: '报告正在生成中，请稍候...',
    generated_at: '2025-03-20 08:00:00',
  },
];
