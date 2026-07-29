import type { Conversation, ChatMessage, QuickQuestion } from '@/types';

// 对话历史列表
export const mockConversations: Conversation[] = [
  {
    id: 1,
    title: 'XX科技2025财务分析',
    last_message: '好的，已为您分析XX科技的盈利能力...',
    last_message_time: '2025-01-15T11:00:00Z',
    message_count: 8,
    task_id: 123,
    is_pinned: true,
    created_at: '2025-01-15T10:30:00Z',
  },
  {
    id: 2,
    title: '盈利能力分析',
    last_message: 'ROE为18.5%，处于行业优秀水平...',
    last_message_time: '2025-01-14T16:00:00Z',
    message_count: 5,
    task_id: 123,
    is_pinned: false,
    created_at: '2025-01-14T15:30:00Z',
  },
  {
    id: 3,
    title: '偿债能力分析',
    last_message: '流动比率2.1，处于合理区间...',
    last_message_time: '2025-01-13T14:20:00Z',
    message_count: 3,
    task_id: 123,
    is_pinned: false,
    created_at: '2025-01-13T14:00:00Z',
  },
  {
    id: 4,
    title: '现金流分析',
    last_message: '经营现金流450万元，造血能力强...',
    last_message_time: '2025-01-12T10:15:00Z',
    message_count: 4,
    task_id: 123,
    is_pinned: false,
    created_at: '2025-01-12T09:30:00Z',
  },
];

// 默认对话消息
export const mockMessages: ChatMessage[] = [
  {
    id: 1,
    role: 'assistant',
    content: '您好！我是审报通财务分析助手。我可以帮您分析财务数据、解读指标含义、解答财务问题。请问有什么可以帮您的？',
    timestamp: '2025-01-15T10:30:00Z',
  },
  {
    id: 2,
    role: 'user',
    content: '这家公司的盈利能力怎么样？',
    timestamp: '2025-01-15T10:31:00Z',
  },
  {
    id: 3,
    role: 'assistant',
    content: '',
    timestamp: '2025-01-15T10:31:10Z',
  },
];

// 快捷问题推荐
export const mockQuickQuestions: QuickQuestion[] = [
  { id: 'q1', text: '支持哪些格式的报表？', category: '使用指南' },
  { id: 'q2', text: '怎么使用审报通？', category: '使用指南' },
  { id: 'q3', text: '什么是勾稽校验？', category: '概念解释' },
  { id: 'q4', text: '可以分析哪些财务指标？', category: '功能说明' },
  { id: 'q5', text: '如何查看数据来源？', category: '使用指南' },
  { id: 'q6', text: '报告可以导出吗？', category: '功能说明' },
];

// 模拟的Agent回复
export const mockAgentResponses: Record<string, { content: string; citations?: { citation_id: number; citation_no: string; text: string }[] }> = {
  default: {
    content: '根据财务数据分析，公司整体财务状况良好。综合评分78分，评级为"良好"。盈利能力优秀，ROE达18.5%，显著高于行业平均水平；偿债能力稳健，资产负债率处于合理区间；成长能力强劲，营收和净利润均保持高速增长。',
  },
  '盈利能力|盈利|roe|ROE|利润': {
    content: '公司盈利能力优秀。具体来看：ROE（净资产收益率）为18.5%[1]，远高于行业平均12%的水平；净利率12.3%[2]，毛利率35.2%[3]，均优于行业平均。这表明公司产品竞争力强，成本控制得当，股东回报能力突出。',
    citations: [
      { citation_id: 1, citation_no: '[1]', text: 'ROE=18.5%' },
      { citation_id: 2, citation_no: '[2]', text: '净利率=12.3%' },
      { citation_id: 3, citation_no: '[3]', text: '毛利率=35.2%' },
    ],
  },
  '偿债|负债|资产负债率|流动比率': {
    content: '公司偿债能力良好。资产负债率为55%[1]，处于40%-60%的合理区间；流动比率2.1[2]，速动比率1.45，均高于安全标准；利息保障倍数4.5倍，利息支付有充分保障。整体来看，公司财务结构稳健，偿债压力不大。',
    citations: [
      { citation_id: 1, citation_no: '[1]', text: '资产负债率=55%' },
      { citation_id: 2, citation_no: '[2]', text: '流动比率=2.1' },
    ],
  },
  '风险|异常|问题': {
    content: '从财务数据来看，主要有以下几点需要关注：1）存货周转率5.2次，低于行业平均6次，存货周转偏慢，建议关注库存管理；2）未分配利润勾稽偏差10%，建议核实利润分配情况；3）整体风险可控，数据可信度较高。',
  },
  '去年|同比|对比|增长': {
    content: '较上年相比，公司多项指标均有改善：营业收入增长25%[1]，净利润增长32.5%[2]，ROE提升3.3个百分点，资产负债率下降3个百分点。整体来看，公司经营状况持续向好，成长势头强劲。',
    citations: [
      { citation_id: 1, citation_no: '[1]', text: '营收增长率=25%' },
      { citation_id: 2, citation_no: '[2]', text: '净利润增长率=32.5%' },
    ],
  },
  '现金流|现金|cash': {
    content: '公司现金流状况良好。经营活动现金流净额450万元[1]，持续为正且同比增长18.4%；经营现金流/净利润为1.22[2]，大于1，说明盈利质量高，利润有真金白银支撑；自由现金流280万元，可自由支配资金充裕。',
    citations: [
      { citation_id: 1, citation_no: '[1]', text: '经营现金流=450万元' },
      { citation_id: 2, citation_no: '[2]', text: '经营现金流/净利润=1.22' },
    ],
  },
  '成长|增长|发展': {
    content: '公司成长能力优秀。营业收入增长率25%[1]，净利润增长率32.5%[2]，总资产增长率12%，营业利润增长率28%，各项成长指标均远高于行业平均水平。公司处于快速发展阶段，成长势头强劲。',
    citations: [
      { citation_id: 1, citation_no: '[1]', text: '营收增长率=25%' },
      { citation_id: 2, citation_no: '[2]', text: '净利润增长率=32.5%' },
    ],
  },
};
