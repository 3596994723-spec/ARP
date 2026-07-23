import type { ReportDetail, ReportItem, CitationDetail } from '@/types';

// 报告列表
export const mockReportList: ReportItem[] = [
  {
    report_id: 4001,
    report_title: 'XX科技有限公司2025年度财务分析报告',
    report_type: 'standard',
    report_type_name: '标准报告',
    version: 1,
    report_status: 'generated',
    llm_polished: true,
    chapter_count: 9,
    metric_count: 32,
    conflict_count: 3,
    total_chapters: 9,
    total_citations: 45,
    summary: 'XX科技2025年度经营状况良好，营业收入同比增长25%，净利润同比增长32.5%，盈利能力突出，偿债能力稳健。',
    file_size: 256000,
    generated_at: '2025-01-15T10:52:00Z',
    preview_url: '/api/v1/report/4001/preview',
    download_url: '/api/v1/report/4001/download',
  },
  {
    report_id: 4002,
    report_title: 'YY贸易有限公司2024年度财务分析报告',
    report_type: 'detailed',
    report_type_name: '详细报告',
    version: 2,
    report_status: 'generated',
    llm_polished: true,
    chapter_count: 12,
    metric_count: 45,
    conflict_count: 5,
    total_chapters: 12,
    total_citations: 62,
    summary: 'YY贸易2024年度实现营收8.5亿元，同比增长15%。毛利率稳中有升，现金流状况良好，整体财务健康。',
    file_size: 384000,
    generated_at: '2025-01-10T14:30:00Z',
    preview_url: '/api/v1/report/4002/preview',
    download_url: '/api/v1/report/4002/download',
  },
  {
    report_id: 4003,
    report_title: 'ZZ制造公司2025年Q3财务分析报告',
    report_type: 'brief',
    report_type_name: '简版报告',
    version: 1,
    report_status: 'generated',
    llm_polished: false,
    chapter_count: 5,
    metric_count: 18,
    conflict_count: 2,
    total_chapters: 5,
    total_citations: 28,
    summary: 'ZZ制造Q3营收同比增长12%，净利润增长8%，受原材料价格上涨影响毛利率略有下降。',
    file_size: 128000,
    generated_at: '2025-01-08T09:15:00Z',
    preview_url: '/api/v1/report/4003/preview',
    download_url: '/api/v1/report/4003/download',
  },
  {
    report_id: 4004,
    report_title: 'AA服务公司2024年度财务分析报告',
    report_type: 'standard',
    report_type_name: '标准报告',
    version: 1,
    report_status: 'generating',
    llm_polished: true,
    chapter_count: 0,
    metric_count: 0,
    conflict_count: 0,
    total_chapters: 0,
    total_citations: 0,
    summary: '报告生成中，请稍候...',
    file_size: 0,
    generated_at: '2025-01-15T11:00:00Z',
    preview_url: '',
    download_url: '',
  },
  {
    report_id: 4005,
    report_title: 'BB科技2025年度财务分析报告',
    report_type: 'standard',
    report_type_name: '标准报告',
    version: 1,
    report_status: 'failed',
    llm_polished: false,
    chapter_count: 0,
    metric_count: 0,
    conflict_count: 0,
    total_chapters: 0,
    total_citations: 0,
    summary: '报告生成失败，请检查上传文件后重试。',
    file_size: 0,
    generated_at: '2025-01-14T16:45:00Z',
    preview_url: '',
    download_url: '',
  },
];

// 报告详情
export const mockReportDetail: ReportDetail = {
  report_id: 4001,
  report_title: 'XX科技有限公司2025年度财务分析报告',
  title: 'XX科技有限公司2025年度财务分析报告',
  company_name: 'XX科技有限公司',
  report_type_name: '标准报告',
  report_period: '2025年度',
  chapter_count: 9,
  metric_count: 32,
  conflict_count: 3,
  generated_at: '2025-01-15T10:52:00Z',
  chapters: [
    {
      chapter_no: '1',
      chapter_title: '公司基本情况',
      sections: [
        {
          section_no: '1.1',
          section_title: '报告期间说明',
          paragraphs: [
            { content: '本报告基于XX科技有限公司2025年度财务数据编制，涵盖资产负债表、利润表、现金流量表三大财务报表的全面分析。' },
            { content: '报告期间为2025年1月1日至2025年12月31日，对比数据为2024年度同期数据。' },
          ],
        },
        {
          section_no: '1.2',
          section_title: '数据来源说明',
          paragraphs: [
            { content: '本报告数据来源于公司提供的财务报表文件，所有数据结论均基于原始报表数据计算得出。' },
            { content: '报告中涉及的每一项量化结论均标注有溯源引用编号，点击可查看数据来源链路。' },
          ],
        },
      ],
    },
    {
      chapter_no: '2',
      chapter_title: '财务状况总览',
      sections: [
        {
          section_no: '2.1',
          section_title: '核心指标速览',
          paragraphs: [
            { content: '公司2025年度营业收入达3,000万元[1]，同比增长25%[2]，净利润370万元[3]，净利率12.3%，处于行业较高水平。' },
            { content: '综合财务健康度评分为78分，评级为“良好”，较上年度提升5分，整体财务状况持续改善。' },
          ],
        },
        {
          section_no: '2.2',
          section_title: '整体评价',
          paragraphs: [
            { content: '公司2025年度经营状况良好，各项财务指标表现优于行业平均水平。盈利能力突出，ROE达18.5%[4]，显著高于行业平均12%的水平；偿债能力稳健，资产负债率55%，处于合理区间；成长能力强劲，营收和净利润均保持25%以上的增速。' },
            { content: '主要关注点：存货周转率低于行业平均，建议关注存货管理效率；未分配利润勾稽存在10%偏差，建议核实利润分配情况。' },
          ],
        },
      ],
    },
    {
      chapter_no: '3',
      chapter_title: '资产负债表分析',
      sections: [
        {
          section_no: '3.1',
          section_title: '资产结构分析',
          paragraphs: [
            { content: '截至2025年末，公司资产总额500万元[5]，较年初增长12%。其中流动资产320万元，占总资产的64%；非流动资产180万元，占比36%。' },
            { content: '货币资金150万元[6]，占流动资产的46.9%，资金充裕；应收账款80万元，占比25%，回款情况良好。' },
          ],
        },
        {
          section_no: '3.2',
          section_title: '负债结构分析',
          paragraphs: [
            { content: '负债总额275万元，资产负债率55%，处于40%-60%的合理区间。流动负债152万元，非流动负债123万元。' },
          ],
        },
        {
          section_no: '3.3',
          section_title: '偿债能力分析',
          paragraphs: [
            { content: '流动比率2.1[7]，速动比率1.45，均处于健康区间，短期偿债能力良好。利息保障倍数4.5倍，利息支付有充分保障。' },
          ],
        },
      ],
    },
    {
      chapter_no: '4',
      chapter_title: '利润表分析',
      sections: [
        {
          section_no: '4.1',
          section_title: '收入分析',
          paragraphs: [
            { content: '2025年度实现营业收入3,000万元，同比增长25%，增长势头强劲。毛利率35.2%，较上年提升2.4个百分点，产品盈利能力增强。' },
          ],
        },
        {
          section_no: '4.2',
          section_title: '成本费用分析',
          paragraphs: [
            { content: '营业成本1,944万元，成本率64.8%；期间费用合计378万元，费用率12.6%，费用控制良好。' },
          ],
        },
        {
          section_no: '4.3',
          section_title: '盈利能力分析',
          paragraphs: [
            { content: '净利润370万元，净利率12.3%[8]，较上年提升1.8个百分点。ROE为18.5%，ROA为8.2%，均显著高于行业平均水平，盈利能力优秀。' },
          ],
        },
      ],
    },
    {
      chapter_no: '5',
      chapter_title: '现金流量表分析',
      sections: [
        {
          section_no: '5.1',
          section_title: '经营活动现金流',
          paragraphs: [
            { content: '经营活动现金流净额450万元[9]，持续为正且同比增长18.4%，公司造血能力强。经营现金流/净利润为1.22，盈利质量高。' },
          ],
        },
        {
          section_no: '5.2',
          section_title: '投资与筹资现金流',
          paragraphs: [
            { content: '投资活动现金流净流出170万元，主要为固定资产购置；筹资活动现金流净流入20万元，整体融资规模较小。' },
          ],
        },
      ],
    },
    {
      chapter_no: '6',
      chapter_title: '营运能力分析',
      sections: [
        {
          section_no: '6.1',
          section_title: '应收账款周转',
          paragraphs: [
            { content: '应收账款周转率8.5次，高于行业平均8次，回款速度较快，应收账款管理良好。' },
          ],
        },
        {
          section_no: '6.2',
          section_title: '存货周转',
          paragraphs: [
            { content: '存货周转率5.2次，低于行业平均6次，存货周转偏慢，建议关注存货管理效率。' },
          ],
        },
      ],
    },
    {
      chapter_no: '7',
      chapter_title: '成长能力分析',
      sections: [
        {
          section_no: '7.1',
          section_title: '收入与利润增长',
          paragraphs: [
            { content: '营业收入增长率25%，净利润增长率32.5%，均远高于行业平均水平，公司成长能力优秀。' },
          ],
        },
      ],
    },
    {
      chapter_no: '8',
      chapter_title: '风险提示与异常说明',
      sections: [
        {
          section_no: '8.1',
          section_title: '勾稽校验异常',
          paragraphs: [
            { content: '本次共执行8项勾稽关系校验，其中5项通过，2项警告，1项不通过。' },
            { content: '主要异常：1）未分配利润勾稽偏差10%，可能存在分红或提取公积；2）存货周转率低于行业均值13.3%。详见冲突检测页面。' },
          ],
        },
        {
          section_no: '8.2',
          section_title: '风险提示',
          paragraphs: [
            { content: '建议关注存货积压风险，优化库存管理；核实未分配利润差异原因；持续监控现金流健康度。' },
          ],
        },
      ],
    },
    {
      chapter_no: '9',
      chapter_title: '数据溯源附录',
      sections: [
        {
          section_no: '9.1',
          section_title: '引用数据来源表',
          paragraphs: [
            { content: '本报告所有量化结论均来源于原始财务报表数据，详细溯源信息可通过点击正文中的引用编号查看。' },
          ],
        },
      ],
    },
  ],
  citations: [
    { citation_id: 1, citation_no: '1', source_description: '利润表-营业收入，第5行' },
    { citation_id: 2, citation_no: '2', source_description: '利润表-同比增长率计算' },
    { citation_id: 3, citation_no: '3', source_description: '利润表-净利润，第30行' },
    { citation_id: 4, citation_no: '4', source_description: '净资产收益率(ROE)计算' },
    { citation_id: 5, citation_no: '5', source_description: '资产负债表-资产总计，第25行' },
    { citation_id: 6, citation_no: '6', source_description: '资产负债表-货币资金，第3行' },
    { citation_id: 7, citation_no: '7', source_description: '流动比率计算' },
    { citation_id: 8, citation_no: '8', source_description: '销售净利率计算' },
    { citation_id: 9, citation_no: '9', source_description: '现金流量表-经营活动现金净流量' },
  ],
};

// 溯源详情
export const mockCitationDetail: CitationDetail = {
  citation_id: 5001,
  citation_no: '1',
  chapter_no: '2.1',
  chapter_title: '核心指标速览',
  context_text: '公司2025年度营业收入达3,000万元[1]，同比增长25%',
  target_value: 3000000,
  target_display: '3,000,000.00元',
  confidence_score: 0.98,
  source_types: {
    parsed_value: {
      count: 1,
      items: [
        {
          statement_name: '利润表',
          item_name: '营业收入',
          raw_value: '3,000,000.00',
          cell_address: 'C5',
        },
      ],
    },
    calculated_value: {
      count: 1,
      items: [
        {
          formula: '营业收入 = 主营业务收入 + 其他业务收入',
          calc_process: '主营业务收入 2,800,000 + 其他业务收入 200,000 = 3,000,000',
          result: 3000000,
        },
      ],
    },
  },
  source_chain: [
    {
      level: 1,
      source_type: 'metric',
      description: '指标结果：营业收入（利润表）',
      source_id: 2100,
      calculation_formula: '取自利润表"营业收入"项目',
      source_value: 3000000,
    },
    {
      level: 2,
      source_type: 'financial_item',
      description: '营业收入（利润表第5行）',
      source_id: 1040,
      statement_name: '利润表',
      sheet_name: '利润表',
      cell_address: 'C5',
      line_no: '5',
      subject_name: '营业收入',
      source_value: 3000000,
      source_file: '利润表2025.xlsx',
    },
  ],
  verification_status: 'verified',
  can_jump_to_source: true,
  jump_info: {
    file_id: 457,
    sheet_name: '利润表',
    cell: 'C5',
  },
};
