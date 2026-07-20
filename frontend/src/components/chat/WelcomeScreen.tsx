import { Sparkles, TrendingUp, Shield, Activity, AlertTriangle, DollarSign, BarChart2 } from 'lucide-react';

interface WelcomeScreenProps {
  onQuestionClick: (question: string) => void;
}

interface QuickQuestion {
  id: string;
  text: string;
  icon: typeof TrendingUp;
  category: string;
}

const questionGroups: { category: string; questions: QuickQuestion[] }[] = [
  {
    category: '盈利能力',
    questions: [
      { id: '1', text: '分析一下这家公司的盈利能力', icon: TrendingUp, category: '盈利能力' },
      { id: '2', text: '毛利率和净利率有什么变化？', icon: DollarSign, category: '盈利能力' },
    ],
  },
  {
    category: '偿债能力',
    questions: [
      { id: '3', text: '资产负债率有什么变化趋势？', icon: BarChart2, category: '偿债能力' },
      { id: '4', text: '流动比率和速动比率是否健康？', icon: Shield, category: '偿债能力' },
    ],
  },
  {
    category: '风险分析',
    questions: [
      { id: '5', text: '主要财务风险有哪些？', icon: AlertTriangle, category: '风险分析' },
      { id: '6', text: '营运效率指标表现怎样？', icon: Activity, category: '风险分析' },
    ],
  },
];

function WelcomeScreen({ onQuestionClick }: WelcomeScreenProps) {
  return (
    <div className="flex items-center justify-center h-full">
      <div className="text-center max-w-xl mx-auto px-6 py-10">
        {/* Icon */}
        <div className="w-14 h-14 mx-auto mb-5 rounded-xl bg-primary-500 flex items-center justify-center">
          <Sparkles className="w-7 h-7 text-white" />
        </div>

        {/* Title */}
        <h2 className="text-xl font-semibold text-slate-900 mb-1.5">
          智能财务分析助手
        </h2>
        <p className="text-sm text-slate-500 mb-8 leading-relaxed">
          上传审计报告后，我可以帮您分析财务数据、解答专业疑问
        </p>

        {/* Quick questions - grouped list */}
        <div className="space-y-5 text-left">
          {questionGroups.map((group) => (
            <div key={group.category}>
              <h3 className="text-xs font-medium text-slate-400 uppercase tracking-wide mb-2 px-1">
                {group.category}
              </h3>
              <div className="space-y-0.5">
                {group.questions.map((q) => {
                  const Icon = q.icon;
                  return (
                    <button
                      key={q.id}
                      onClick={() => onQuestionClick(q.text)}
                      className="w-full flex items-center gap-3 px-3 py-2 rounded-lg text-sm text-slate-700 hover:bg-slate-50 hover:text-slate-900 transition-colors"
                    >
                      <Icon className="w-4 h-4 text-slate-400 flex-shrink-0" />
                      <span>{q.text}</span>
                    </button>
                  );
                })}
              </div>
            </div>
          ))}
        </div>

        {/* Tips */}
        <div className="mt-8 flex items-center justify-center gap-2 text-xs text-slate-400">
          <div className="flex items-center gap-1">
            <kbd className="px-1.5 py-0.5 bg-slate-100 rounded text-slate-500 font-mono text-[11px]">Enter</kbd>
            <span>发送</span>
          </div>
          <span className="text-slate-300">·</span>
          <div className="flex items-center gap-1">
            <kbd className="px-1.5 py-0.5 bg-slate-100 rounded text-slate-500 font-mono text-[11px]">Shift+Enter</kbd>
            <span>换行</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default WelcomeScreen;
