import type { QuickQuestion } from '@/types/chat';

// 财务分析领域的主题关键词表，用于从回答内容中识别相关话题
const TOPIC_KEYWORDS: Record<string, string[]> = {
  '盈利能力': ['盈利', '利润', '毛利率', '净利率', '赚钱', '毛利'],
  '成本控制': ['成本', '费用', '采购', '营业成本', '降本', '省钱'],
  '偿债能力': ['还债', '偿债', '负债', '资产负债率', '流动比率', '速动比率', '短期周转'],
  '营运能力': ['周转', '存货', '收款', '营运', '压货'],
  '现金流': ['现金流', '现金', '资金链', '回笼'],
  '增长能力': ['增长', '收入', '营收', '有发展'],
  '风险问题': ['风险', '冲突', '勾稽', '问题点', '隐患'],
  '数据依据': ['数据来源', '来源', '报表', '指标', '数据'],
};

// 针对不同主题的追问措辞模板
const TOPIC_TEMPLATES = [
  '关于「{topic}」，能再详细分析一下吗？',
  '针对「{topic}」的情况，有什么具体的改进建议？',
  '「{topic}」的相关数据依据是什么？',
];

// 兜底问题（当回答中没有识别出明确主题时使用）
const FALLBACK_QUESTIONS = [
  '能再详细讲讲刚才的回答吗？',
  '这些结论的数据来源在哪里？',
  '基于当前情况，最该优先做什么？',
];

function detectTopics(content: string): string[] {
  const matched: string[] = [];
  for (const [name, keywords] of Object.entries(TOPIC_KEYWORDS)) {
    if (keywords.some((kw) => content.includes(kw))) {
      matched.push(name);
    }
  }
  return [...new Set(matched)];
}

/**
 * 根据回答内容生成与之相关的快捷问题（最多 3 个）
 */
export function buildRelatedQuestions(content: string | null | undefined): QuickQuestion[] {
  if (!content) return [];

  const topics = detectTopics(content);
  const questions: QuickQuestion[] = [];

  topics.forEach((topic, i) => {
    const template = TOPIC_TEMPLATES[i % TOPIC_TEMPLATES.length];
    questions.push({
      id: `rq-${i}`,
      text: template.replace('{topic}', topic),
      category: '关联追问',
    });
  });

  let fillIdx = 0;
  while (questions.length < 3 && fillIdx < FALLBACK_QUESTIONS.length) {
    questions.push({
      id: `rq-f${fillIdx}`,
      text: FALLBACK_QUESTIONS[fillIdx],
      category: '关联追问',
    });
    fillIdx++;
  }

  return questions.slice(0, 3);
}